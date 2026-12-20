# Blorptopia's ATS
For tracking your applications to various companies.

## Warning
This was made in an afternoon with the goal of creating a quick and dirty UI around the postgres database I was previously curating by hand by manually making SQL queries.
As such, this does not support multi tenacy nor authentication nor does it plan to. The code behind this isn't *great* either :sweat_smile:, but it works and that's what matters in this specific project.

## Screenshots
<img src="docs/images/applications.png" alt="A list of applications showing the status of the application, the name of the company and when you applied to it.">
<img src="docs/images/companies.png" alt="A list of companies showing the name of the company, and how many times you have applied to each company.">

## Running locally
```sh
# If you for example run postgres in docker, you might have to change the database url
cp config.example.toml config.toml 
cargo sqlx db setup
```

### If you use poetry
```py
poetry install
poetry run uvicorn ats:app
```

### If you use uv
```py
uv sync
uv run uvicorn ats:app
```
