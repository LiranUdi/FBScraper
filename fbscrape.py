#!/usr/bin/env python3
"""
Web scraper for FBref.com to collect football match data.

Author: LiranUdi
Date: 2025-09-22
Version: 1.0
License: MIT
GitHub: https://github.com/LiranUdi

This script scrapes match data from FBref for a selected football league and
one or more seasons, processes it, and exports to CSV.

Usage:
------
    python fbscrape.py --league premier_league --years 2023-2024 2022-2023

    To see help:
    python fbscrape.py --help
"""

import requests
import pandas as pd
import numpy as np
from bs4 import BeautifulSoup
import time
import re
import warnings
from datetime import date
import argparse
import sys

warnings.filterwarnings('ignore')

def scrape_league_matches(league_url, league_id, league_name, years=None):
    """
    Scrapes match data from FBref for a specific league and one or more seasons.
    This function retrieves the match schedule for the specified league, processes
    it into a clean DataFrame, and returns the data.

    Args:
        league_url (str): URL of the league page on FBref.com.
        league_id (int): The unique ID of the league.
        league_name (str): The name of the league (e.g., 'Premier-League').
        years (list, optional): List of seasons to scrape. If None, current and previous seasons are scraped.

    Returns:
        pd.DataFrame: A DataFrame containing the scraped and cleaned match data.
    """
    print(f"Scraping data from {league_url}")
    
    if years is None:
        # If no years are specified, scrape the current and previous season
        current_year = date.today().year
        prev_year = current_year - 1
        years = [f"{prev_year}-{current_year}"]
    
    all_matches = []

    # Loop through each season to scrape data
    for year in years:
        print(f"[+] Scraping season: {year}")
        season_url = f"{league_url}/{year}/schedule/{year}-{league_name}-Scores-and-Fixtures"
        print(f"[*] URL: {season_url}")
        
        # Send GET request to retrieve the season's schedule
        headers = {'User-Agent': 'Mozilla/5.0'}
        response = requests.get(season_url, headers=headers)
        
        # Handle failed request
        if response.status_code != 200:
            print(f"[-] Failed to retrieve data for {year}. Status code: {response.status_code}")
            continue
            
        # Parse HTML content
        soup = BeautifulSoup(response.content, 'html.parser')
        table_id = f'sched_{year}_{league_id}_1'
        schedule_table = soup.find('table', {'id': table_id})
        
        # If no table found, skip this season
        if not schedule_table:
            print(f"[-] Could not find schedule table for {year}")
            continue
        
        # Convert the schedule table into a DataFrame
        schedule_df = pd.read_html(str(schedule_table))[0]
        
        # Flatten multi-index column names if necessary
        if isinstance(schedule_df.columns, pd.MultiIndex):
            schedule_df.columns = [' '.join(col).strip() for col in schedule_df.columns.values]
        
        # Clean out any rows that contain header information or invalid data
        schedule_df = schedule_df[~schedule_df['Date'].str.contains('Date', na=False)]
        
        # Process the match data
        matches = clean_match_data(schedule_df)
        matches['Season'] = year  # Add season column
        all_matches.append(matches)

        # Be respectful to the server and wait before next request
        time.sleep(2)
        
    # Combine match data for all seasons
    return pd.concat(all_matches, ignore_index=True) if all_matches else pd.DataFrame()

def clean_match_data(df):
    """
    Cleans and formats the raw match data from FBref into a usable format.
    This includes extracting match scores, xG (expected goals), and formatting
    date and time values.

    Args:
        df (pd.DataFrame): The raw schedule DataFrame from FBref.

    Returns:
        pd.DataFrame: The cleaned and processed match data.
    """
    df = df.copy()
    df.columns = [col.strip() for col in df.columns]  # Strip whitespace from column names
    
    # Define required columns for analysis
    required_columns = ['Date', 'Time', 'Home', 'Away', 'Score', 'Venue', 'Attendance', 'xG', 'Referee']
    available_columns = [col for col in required_columns if col in df.columns]
    df = df[available_columns].copy()
    
    # Remove rows with missing dates
    df = df[~df['Date'].isna()]
    
    # Extract match scores and store home/away goals separately
    if 'Score' in df.columns:
        score_pattern = r'(\d+)–(\d+)'  # Pattern to match goal scores (e.g., '2–1')
        df['HomeGoals'] = np.nan
        df['AwayGoals'] = np.nan
        for idx, row in df.iterrows():
            if pd.notna(row['Score']) and row['Score'] != '':
                match = re.search(score_pattern, str(row['Score']))
                if match:
                    df.at[idx, 'HomeGoals'] = int(match.group(1))
                    df.at[idx, 'AwayGoals'] = int(match.group(2))
        df['TotalGoals'] = df['HomeGoals'] + df['AwayGoals']
    
    # Extract xG (expected goals) data if available
    if 'xG' in df.columns:
        xg_pattern = r'(\d+\.\d+)–(\d+\.\d+)'  # Pattern to match xG values
        df['HomeXG'] = np.nan
        df['AwayXG'] = np.nan
        for idx, row in df.iterrows():
            if pd.notna(row['xG']) and row['xG'] != '':
                match = re.search(xg_pattern, str(row['xG']))
                if match:
                    df.at[idx, 'HomeXG'] = float(match.group(1))
                    df.at[idx, 'AwayXG'] = float(match.group(2))
        df['TotalXG'] = df['HomeXG'] + df['AwayXG']
    
    # Convert 'Date' column to datetime format
    df['Date'] = pd.to_datetime(df['Date'], errors='coerce')
    
    return df

def scrape_multiple_leagues(league_urls, years=None):
    """
    Scrapes data from multiple leagues and combines them into one DataFrame.
    This function loops through a list of league URLs and scrapes data for
    each league.

    Args:
        league_urls (list): List of league URLs and associated metadata.
        years (list, optional): List of seasons to scrape.

    Returns:
        pd.DataFrame: A DataFrame containing data from all scraped leagues.
    """
    all_leagues_data = []
    for league_url in league_urls:
        league_name = league_url.split('/')[-1]
        league_data = scrape_league_matches(league_url, years)
        if not league_data.empty:
            league_data['League'] = league_name  # Add league name to the data
            all_leagues_data.append(league_data)
        time.sleep(5)  # Wait to avoid overloading the server
    return pd.concat(all_leagues_data, ignore_index=True) if all_leagues_data else pd.DataFrame()

def parse_arguments():
    """
    Parses command-line arguments for the script.
    This function handles arguments for league selection, years, and the option
    to list available leagues.

    Returns:
        argparse.Namespace: Parsed arguments.
    """
    parser = argparse.ArgumentParser(
        description="Scrape match data from FBref.com for a specific football league and seasons."
    )
    parser.add_argument(
        '--league', type=str, required=False, help="League to scrape (e.g., premier_league, la_liga)"
    )
    parser.add_argument(
        '--years', nargs='+', help="Seasons to scrape, e.g., --years 2024-2025 2023-2024"
    )
    parser.add_argument(
        '--list-leagues', action='store_true', help="List all available leagues"
    )
    return parser.parse_args()

def main():
    """
    Main function to handle the execution flow of the script. It handles parsing
    command-line arguments, calling the scraping functions, and saving the
    resulting data to CSV.
    """
    leagues = {
        'premier_league': ["https://fbref.com/en/comps/9", 9, "Premier-League"],
        'la_liga': ["https://fbref.com/en/comps/12", 12, "La-Liga"],
        'bundesliga': ["https://fbref.com/en/comps/20", 20, "Bundesliga"],
        'serie_a': ["https://fbref.com/en/comps/11", 11, "Serie-A"],
        'ligue_1': ["https://fbref.com/en/comps/13", 13, "Ligue-1"]
    }

    args = parse_arguments()

    # If --list-leagues is provided, print available leagues and exit
    if args.list_leagues:
        print("Available leagues:")
        for key in leagues:
            print(f" - {key}")
        sys.exit(0)

    # If no league is specified, show an error and exit
    if not args.league:
        print("No league specified. Use --league or --help for usage.")
        sys.exit(1)

    # Validate the league input
    if args.league not in leagues:
        print(f"Invalid league: {args.league}. Use --list-leagues to see available options.")
        sys.exit(1)

    league_url, league_id, league_name = leagues[args.league]
    years = args.years if args.years else None

    print(f"[+] Scraping {args.league} for seasons: {years if years else 'current'}")
    data = scrape_league_matches(league_url, league_id, league_name, years)

    if not data.empty:
        filename = f"{args.league}_data.csv"
        data.to_csv(filename, index=False)
        print(f"[✓] Saved {len(data)} matches to {filename}")
    else:
        print("[-] No data scraped.")

if __name__ == "__main__":
    main()