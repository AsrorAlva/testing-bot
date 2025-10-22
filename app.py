from flask import Flask, render_template, request, jsonify
from dotenv import load_dotenv
import os
import pandas as pd
import mysql.connector
from mysql.connector import Error
from subprocess import Popen

load_dotenv()

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = os.getenv('UPLOAD_FOLDER')
app.config['CSV_FOLDER'] = os.getenv('CSV_FOLDER')
app.config['ZIP_FOLDER'] = os.getenv('ZIP_FOLDER')

os.makedirs(app.config['CSV_FOLDER'], exist_ok=True)
os.makedirs(app.config['ZIP_FOLDER'], exist_ok=True)


def get_db_connection():
    try:
        conn = mysql.connector.connect(
            host=os.getenv('DB_HOST'),
            user=os.getenv('DB_USER'),
            password=os.getenv('DB_PASSWORD'),
            database=os.getenv('DB_NAME')
        )
        return conn
    except Error as e:
        print(f"Database connection error: {e}")
        return None


@app.route('/')
def index():
    return render_template('index.html')

@app.route('/file-preview', methods=['GET'])
def file_preview():
    """Menampilkan preview data CSV terbaru yang diupload"""
    try:
        
        csv_files = sorted(
            [f for f in os.listdir(app.config['CSV_FOLDER']) if f.endswith('.csv')],
            key=lambda f: os.path.getmtime(os.path.join(app.config['CSV_FOLDER'], f)),
            reverse=True
        )

        if not csv_files:
            return jsonify({'error': 'Belum ada file CSV diunggah.'}), 404

        latest_csv = csv_files[0]
        csv_path = os.path.join(app.config['CSV_FOLDER'], latest_csv)
        df = pd.read_csv(csv_path)
        preview_data = df.head(10).to_dict(orient='records')

        zip_files = sorted(
            [f for f in os.listdir(app.config['ZIP_FOLDER']) if f.endswith('.zip')],
            key=lambda f: os.path.getmtime(os.path.join(app.config['ZIP_FOLDER'], f)),
            reverse=True
        )

        latest_zip = zip_files[0] if zip_files else None

        return jsonify({
            'csv_name': latest_csv,
            'zip_name': latest_zip,
            'preview_data': preview_data
        })

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/upload', methods=['POST'])
def upload_files():
    csv_file = request.files.get('csv_file')
    zip_file = request.files.get('zip_file')

    if not csv_file or not zip_file:
        return jsonify({'error': 'Both CSV and ZIP files are required'}), 400

    csv_path = os.path.join(app.config['CSV_FOLDER'], csv_file.filename)
    zip_path = os.path.join(app.config['ZIP_FOLDER'], zip_file.filename)

    csv_file.save(csv_path)
    zip_file.save(zip_path)

    # Parse CSV and insert to DB
    try:
        df = pd.read_csv(csv_path)
        conn = get_db_connection()
        if conn:
            cursor = conn.cursor()
            cursor.execute("INSERT INTO uploads (csv_name, zip_name) VALUES (%s, %s)", (csv_file.filename, zip_file.filename))
            conn.commit()

            for _, row in df.iterrows():
                # Ganti NaN jadi string kosong biar MySQL gak error
                data = row.fillna('').to_dict()

                cursor.execute("""
                    INSERT INTO form_data (name, email, phone, address, date1, day2, month2, year2, file_path)
                    VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)
                """, (
                    data.get('name', ''),
                    data.get('email', ''),
                    data.get('phone', ''),
                    data.get('address', ''),
                    data.get('date1', ''),
                    data.get('day2', ''),
                    data.get('month2', ''),
                    data.get('year2', ''),
                    zip_path
                ))

            conn.commit()
            cursor.close()
            conn.close()

    except Exception as e:
        return jsonify({'error': f'CSV parsing error: {e}'}), 400

    return jsonify({'message': 'Files uploaded, parsed, and saved successfully!'})


@app.route('/run-bot', methods=['POST'])
def run_bot():
    # Run the bot script asynchronously
    Popen(["python", "bot_runner.py"])
    return jsonify({'message': 'Bot automation started!'})




if __name__ == '__main__':
    app.run(port=int(os.getenv('PORT', 5001)), debug=True)
