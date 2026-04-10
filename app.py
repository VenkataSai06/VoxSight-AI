from flask import Flask, render_template
from flask_cors import CORS
from backend.apis import api_blueprint

# Configure templates and static paths to the new frontend layout
app = Flask(__name__, 
            template_folder='frontend/templates', 
            static_folder='frontend/static')
CORS(app)

# Register all API routes from backend
app.register_blueprint(api_blueprint)

@app.route('/')
def home():
    # Render Chat UI layout
    return render_template('index.html')

@app.route('/about')
def about():
    return render_template('about.html')

@app.route('/skill_gap')
@app.route('/skill_gap/')
def skill_gap():
    return render_template('skill_gap.html')

if __name__ == '__main__':
    app.run(debug=True, port=5000)
