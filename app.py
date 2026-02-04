import os
from functools import wraps
from flask import Flask, redirect, render_template, request, send_from_directory, flash, session, url_for
from markdown import markdown
import yaml
import bcrypt

app = Flask(__name__)
app.secret_key='secret' 

def valid_credentials(username, password):
    credentials = load_user_credentials()

    if username in credentials:
        stored_password = credentials[username].encode('utf-8')
        return bcrypt.checkpw(password.encode('utf-8', stored_password))
    else:
        return False

def load_user_credentials():
    filename = 'users.yml'
    root_dir = os.path.dirname(__file__)
    if app.config['TESTING']:
        credentials_path = os.path.join(root_dir, 'tests', filename)
    else:
        credentials_path = os.path.join(root_dir, "cms", filename)

    with open(credentials_path, 'r') as file:
        return yaml.safe_load(file)


def user_signed_in():
    if 'username' not in session:
        return False
    
    return True

def require_signed_in_user(func):
    @wraps(func)
    def decorated_function(*args, **kwargs):
        if not user_signed_in():
            flash("You must be signed in to do that.")
            return redirect(url_for('login'))
        else:
            return func(*args, **kwargs)
        
    return decorated_function

def get_data_path():
    if app.config['TESTING']:
        return os.path.join(os.path.dirname(__file__), 'tests', 'data')
    else:
        return os.path.join(os.path.dirname(__file__), 'cms', 'data')

@app.route("/")
def index():
    data_dir = get_data_path()
    files = [os.path.basename(path) for path in os.listdir(data_dir) if not path.startswith(".")]
    session['logged_in'] = False
    return render_template('index.html', files=files, logged_in = session['logged_in'])

@app.route("/<file_name>")
def get_file(file_name):
    
    data_dir = get_data_path()
    file_path = os.path.join(data_dir, file_name)
    
    if os.path.isfile(file_path):
        if file_name.endswith('.md'):
            with open(file_path, 'r') as file:
                content = markdown(file.read())
            return render_template('markdown.html', content=content)
        else:
            return send_from_directory(data_dir, file_name)
    
    else:
        flash(f"{file_name} does not exist.")
        return redirect(url_for('index'))
    
@app.route("/<file_name>/edit")
@require_signed_in_user
def edit_file(file_name):
    data_dir = get_data_path()
    file_path = os.path.join(data_dir, file_name)

    if os.path.isfile(file_path):
        with open(file_path, 'r') as file:
            content = file.read()
            return render_template('edit.html', content=content, file_name=file_name)
        
    else:
        flash(f"{file_name} does not exist.")
        return redirect(url_for('index'))
    
@app.route("/<file_name>", methods=["POST"])
@require_signed_in_user
def update_file(file_name):
    data_dir = get_data_path()
    file_path = os.path.join(data_dir, file_name)

    content = request.form["content"]
    if os.path.isfile(file_path):
        with open(file_path, 'w') as file:
            file.write(f'{content}')
            
        flash(f"{file_name} has been updated.", "success")
        session.modified = True
        return redirect(url_for('index'))
    
    else:
        return redirect(url_for('index'))
    
@app.route("/new")
@require_signed_in_user
def new_file():
    return render_template('new.html')

@app.route("/create", methods=["POST"])
@require_signed_in_user
def add_file():
    title = request.form.get("new_document", '').strip()
    data_dir = get_data_path()
    file_path = os.path.join(data_dir, title)
    if os.path.isfile(file_path):
        flash(f"{title} already exists")
        return render_template('new.html'), 422
    
    elif not title:
        flash("A name is required.")
        session.modified = True
        return render_template('new.html'), 422
    
    else:
        with open(file_path, 'w') as file:
            file.write('')
        
        flash(f"{title} has been created.", "success")
        session.modified = True
        return redirect(url_for('index'))

@app.route("/<file_name>/delete", methods=["POST"])
@require_signed_in_user
def delete_file(file_name):
    data_dir = get_data_path()
    file_path = os.path.join(data_dir, file_name)

    if os.path.isfile(file_path):
        os.remove(file_path)
        
        flash(f"{file_name} has been deleted")
        session.modified = True

    else:
        flash(f"{file_name} does not exist.")    
    
    return redirect(url_for('index'))

@app.route("/users/signin")
def login():
    return render_template('login.html')

@app.route("/users/signin", methods=["POST"])
def check_credentials():
    username = request.form.get("username")
    password = request.form.get("password")

    if valid_credentials(username, password):
        flash("Welcome!")
        session['username'] = username
        return redirect(url_for('index'))

    else:
        flash("Invalid credentials")
        return render_template('login.html'), 422

@app.route("/users/signout", methods=["POST"])
def sign_out():
    session.pop('username', None)
    flash("You have been signed out.")
    return redirect(url_for('index'))
    
if __name__ == "__main__":
    app.run(debug=True, port=5003)