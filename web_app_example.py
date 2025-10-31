# web_app_example.py
# Example of a vulnerable web application with SQL injection flaw.
# Downloaded with:
# wget https://cf-courses-data.s3.us.cloud-object-storage.appdomain.cloud/IBM-CD0267EN-SkillsNetwork/labs/module3/web_app_example.py


from flask import Flask

app = Flask(__name__)

@app.route("/")
def login():

  username = request.values.get('username')
  password = request.values.get('password')

  # Prepare database connection.
  db = pymysql.connect("localhost")
  cursor = db.cursor()

  # Execute the SQL query concatenating user-provided input.
  sql = "SELECT * FROM users WHERE username = '" + username + "' AND password = '" + password + "'"
  cursor.execute(sql)

  # If the query returns any matching record, consider the current user logged in.
  record = cursor.fetchone()
  if record:
    session['logged_user'] = username

  # Disconnect from server.
  db.close()
