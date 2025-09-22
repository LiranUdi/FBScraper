# FBref Scraper

A Python script to scrape football match data from FBref.com and save it as CSV files.

### Requirements

Install dependencies using:
```bash
pip install -r requirements.txt
```

#### Dependencies:
 - beautifulsoup4
 - requests
 - pandas
 - numpy
 - lxml
 - tqdm
 - and more… (see requirements.txt)

#### Usage
##### Scrape match data for a league:
```bash
python fbscrape.py --league premier_league --years 2023-2024 2022-2023
```

##### List available leagues:
```bash
python fbscrape.py --list-leagues
```

##### Show help:
```bash
python fbscrape.py --help
```

### Supported Leagues
 - Premier League (premier_league)
 - La Liga (la_liga)
 - Bundesliga (bundesliga)
 - Serie A (serie_a)
 - Ligue 1 (ligue_1)