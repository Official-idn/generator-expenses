# app.py
# File utama Backend Flask untuk Smart Expense Data Generator

import io
from datetime import datetime, timedelta
import calendar

import pandas as pd
from flask import Flask, render_template, jsonify, request

# Impor kelas generator (kita akan membuatnya di bagian selanjutnya)
from expense_generator import SmartExpenseGenerator

# 1. Konfigurasi Logging
import logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')

# 2. Inisialisasi Aplikasi Flask
app = Flask(__name__, template_folder='.')

# 2. Path ke file data target
target_csv_path = 'true-target.csv'

def load_and_clean_data(csv_path):
    """
    Memuat data dari file CSV, membersihkan kolom numerik,
    dan mem-parsing tanggal.
    """
    df = pd.read_csv(csv_path, thousands='.')

    # Mem-parsing tanggal dan mengekstrak Bulan serta Tahun
    df['Tanggal Laporan'] = pd.to_datetime(df['Tanggal Laporan'], format='%d/%m/%Y')
    df['Bulan'] = df['Tanggal Laporan'].dt.month
    df['Tahun'] = df['Tanggal Laporan'].dt.year
    
    return df

# 3. Muat data saat aplikasi dimulai
df_targets = load_and_clean_data(target_csv_path)

# 4. Routing Aplikasi
@app.route('/')
def index():
    """Merender halaman utama frontend."""
    return render_template('index.html')

@app.route('/get-target', methods=['POST'])
def get_target():
    """
    Menerima permintaan Bulan & Tahun, lalu mengembalikan data target
    untuk periode tersebut dalam format JSON.
    """
    try:
        data = request.get_json()
        if not data or 'year' not in data or 'month' not in data:
            return jsonify({"error": "Data tidak lengkap. Harus ada 'year' dan 'month'."}), 400

        year = int(data.get('year'))
        month = int(data.get('month'))

        # Validasi input
        if not (2023 <= year <= 2025):
            return jsonify({"error": "Tahun harus antara 2023 dan 2025."}), 400
        if not (1 <= month <= 12):
            return jsonify({"error": "Bulan harus antara 1 dan 12."}), 400

        # Filter DataFrame untuk menemukan target yang cocok
        target_row = df_targets[(df_targets['Tahun'] == year) & (df_targets['Bulan'] == month)]

        if not target_row.empty:
            # Ambil baris pertama sebagai Series dan konversi ke dictionary
            target_dict = target_row.iloc[0].to_dict()

            # Konversi tipe data numpy ke tipe data Python standar agar aman untuk JSON
            for key, value in target_dict.items():
                if isinstance(value, pd.Timestamp):
                    target_dict[key] = value.strftime('%Y-%m-%d')
                elif pd.api.types.is_number(value):
                    target_dict[key] = float(value)

            return jsonify(target_dict)
        else:
            return jsonify({"error": "Data target tidak ditemukan untuk periode yang dipilih."}), 404
    except ValueError:
        return jsonify({"error": "Year dan month harus berupa angka."}), 400
    except Exception as e:
        return jsonify({"error": f"Terjadi kesalahan: {str(e)}"}), 500

@app.route('/generate-data', methods=['POST'])
def generate_data():
    """
    Menerima data target dari frontend, memanggil generator, dan
    mengembalikan dataset transaksi harian yang dihasilkan.
    """
    try:
        target_data = request.get_json()

        if not target_data or 'Tanggal Laporan' not in target_data:
            return jsonify({"error": "Data target tidak diterima atau tidak lengkap."}), 400

        # Ekstrak tahun dan bulan dari data target
        report_date = datetime.strptime(target_data['Tanggal Laporan'], '%Y-%m-%d')
        year, month = report_date.year, report_date.month

        # Validasi tanggal
        if not (2023 <= year <= 2025) or not (1 <= month <= 12):
            return jsonify({"error": "Periode tidak valid."}), 400

        # Tentukan tanggal mulai dan akhir untuk generator
        start_date = datetime(year, month, 1)
        _, num_days = calendar.monthrange(year, month)
        end_date = datetime(year, month, num_days)

        # Inisialisasi dan jalankan generator
        generator = SmartExpenseGenerator()
        generated_df = generator.generate(target_data, start_date, end_date)

        # Ubah format tanggal di DataFrame final untuk konsistensi JSON
        generated_df['Tanggal_Transaksi'] = generated_df['Tanggal_Transaksi'].dt.strftime('%Y-%m-%d')

        # Konversi DataFrame hasil ke JSON
        result_json = generated_df.to_json(orient='records')

        return result_json
    except ValueError as e:
        return jsonify({"error": f"Format data tidak valid: {str(e)}"}), 400
    except Exception as e:
        return jsonify({"error": f"Terjadi kesalahan dalam generasi: {str(e)}"}), 500

# 5. Menjalankan Aplikasi
if __name__ == '__main__':
    app.run(debug=True)