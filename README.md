# AI Powered Student Project Recommendation System

Flask + MySQL + Bootstrap 5 + scikit-learn.

## Features
Student register/login, profile, AI recommendations, project details, favourites,
history, search and filter, admin login, dashboard, add/edit/delete projects.

## Folder structure
    studentproject/
      app.py            routes (pages)
      db.py             MySQL connection
      recommender.py    AI logic
      setup_db.py       one-time database setup
      schema.sql        tables
      sample_data.sql   16 sample projects
      requirements.txt
      .env.example
      templates/        HTML pages
      static/           css, js, images

## Setup on Windows with PyCharm
1. Install Python 3.11 or newer, PyCharm, and MySQL Server 8 (remember the root password).
   (Tamil: MySQL install pannum podhu kudukkara password-a note panni vechikkonga.)
2. Extract the ZIP. PyCharm > File > Open > choose the `studentproject` folder.
3. File > Settings > Project > Python Interpreter > Add a new virtualenv (.venv).
4. Open the PyCharm Terminal and run: `pip install -r requirements.txt`
5. Run `copy .env.example .env`, then edit `.env`: set DB_PASSWORD, SECRET_KEY, ADMIN_PASSWORD.
   (Tamil: password-la # irundha quotes-kulla podunga.)
6. Make sure the MySQL service is running (Windows Services > MySQL80).
7. Run `python setup_db.py`. You should see "Database ready."
8. Run `python app.py` and open http://127.0.0.1:5000

## Using it
- Student: Register > Log in > save Profile > Recommend projects.
- Admin: open the Admin link, use ADMIN_EMAIL and ADMIN_PASSWORD from `.env`.
  Changing `.env` later does not change an already created admin password.

## Database setup
`setup_db.py` creates the database, the tables (users, projects, favourites, history),
the sample projects and the admin. No manual SQL needed.

## How the AI works (for viva)
1. Each project becomes text (skills, domain, technologies, title, description).
2. TF-IDF turns text into numbers. Rare, meaningful words get more weight.
3. Cosine similarity compares your skills and interests with each project (0 to 1).
4. Score = 70% similarity + 10% department + 10% experience + 10% chosen difficulty.
Projects with zero similarity are not shown. Year is stored but not used in the score.
This is content-based filtering: no model training or past user data is needed.
The score is a ranking value, not an accuracy percentage.
(Tamil: unga skills-um project words-um evlo match aagudhu nu paakudhu.)

## Common errors
- Access denied: wrong DB_PASSWORD in `.env`.
- Can't connect: MySQL service is not running.
- ModuleNotFoundError: select the .venv interpreter and repeat step 4.

## Notes
For local, academic use. Bootstrap loads from a CDN, so keep the internet on.
Before public hosting add HTTPS, login rate limiting and a production server.
