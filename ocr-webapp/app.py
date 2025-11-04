from flask import Flask, request, render_template, jsonify, redirect, url_for, session, send_file
import os
from google.cloud import vision
from dotenv import load_dotenv
import io
from datetime import datetime
import pandas as pd
from werkzeug.security import generate_password_hash, check_password_hash
import secrets

# 環境変数の読み込み
load_dotenv()

app = Flask(__name__)
app.config['SECRET_KEY'] = secrets.token_hex(16)
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB
app.config['UPLOAD_FOLDER'] = 'static/uploads'
app.config['SESSION_TYPE'] = 'filesystem'

# フォルダ作成
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
os.makedirs('temp_results', exist_ok=True)

# Google Cloud Vision API クライアント
try:
    client = vision.ImageAnnotatorClient()
except Exception as e:
    print(f"Warning: Google Vision API initialization failed: {e}")
    client = None

# ダミーユーザーデータベース（本番環境ではデータベースを使用）
USERS = {
    'test': {
        'password': generate_password_hash('password123'),
        'email': 'test@example.com',
        'name': 'テストユーザー'
    }
}

# ========== 認証関連 ==========

@app.route('/')
def index():
    """トップページ - ログイン画面にリダイレクト"""
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    """ログイン画面"""
    if request.method == 'POST':
        login_id = request.form.get('login_id')
        password = request.form.get('password')
        
        # ユーザー認証（簡易版）
        user = USERS.get(login_id)
        if user and check_password_hash(user['password'], password):
            session['user_id'] = login_id
            session['user_name'] = user['name']
            return redirect(url_for('dashboard'))
        else:
            return render_template('login.html', error='ログインIDまたはパスワードが間違っています')
    
    return render_template('login.html')

@app.route('/logout')
def logout():
    """ログアウト"""
    session.clear()
    return redirect(url_for('login'))

@app.route('/password_reset', methods=['GET', 'POST'])
def password_reset():
    """パスワードリセット画面"""
    if request.method == 'POST':
        email = request.form.get('email')
        
        # 実際のアプリではメール送信処理を実装
        # ここでは成功画面を表示
        return render_template('password_reset.html', success=True)
    
    return render_template('password_reset.html')

# ========== メイン機能 ==========

@app.route('/dashboard')
def dashboard():
    """ダッシュボード - OCRメイン画面"""
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    return render_template('dashboard.html', user_name=session.get('user_name', 'ゲスト'))

@app.route('/process_ocr', methods=['POST'])
def process_ocr():
    """OCR処理"""
    if 'user_id' not in session:
        return jsonify({'error': '認証が必要です'}), 401
    
    try:
        # ファイルの確認
        if 'file' not in request.files:
            return jsonify({'error': 'ファイルが選択されていません'}), 400
        
        file = request.files['file']
        
        if file.filename == '':
            return jsonify({'error': 'ファイルが選択されていません'}), 400
        
        # ファイル保存
        filename = f"upload_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{file.filename}"
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)
        
        # OCR処理実行
        if client:
            with open(filepath, 'rb') as image_file:
                content = image_file.read()
            
            image = vision.Image(content=content)
            response = client.text_detection(image=image)
            
            if response.error.message:
                raise Exception(f'API Error: {response.error.message}')
            
            texts = response.text_annotations
            extracted_text = texts[0].description if texts else ''
            
            # 結果を保存（セッションに保存）
            result_id = datetime.now().strftime('%Y%m%d_%H%M%S')
            session['ocr_result'] = {
                'id': result_id,
                'text': extracted_text,
                'image_path': filename,
                'timestamp': datetime.now().isoformat()
            }
            
            return jsonify({
                'success': True,
                'result_id': result_id
            })
        else:
            # Google API未設定の場合のテストデータ
            result_id = datetime.now().strftime('%Y%m%d_%H%M%S')
            session['ocr_result'] = {
                'id': result_id,
                'text': 'テストデータ\n納品先: イオテック有\n納品元: 花企画\n納品日: 2025/02/04',
                'image_path': filename,
                'timestamp': datetime.now().isoformat()
            }
            
            return jsonify({
                'success': True,
                'result_id': result_id
            })
            
    except Exception as e:
        return jsonify({'error': f'処理中にエラーが発生しました: {str(e)}'}), 500

@app.route('/result')
def result():
    """結果表示画面"""
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    ocr_result = session.get('ocr_result')
    if not ocr_result:
        return redirect(url_for('dashboard'))
    
    # 画像URLの生成
    image_url = url_for('static', filename=f"uploads/{ocr_result['image_path']}")
    
    # OCR結果から構造化データを生成（簡易版）
    text = ocr_result['text']
    data = parse_ocr_text(text)
    
    return render_template('result.html', 
                         image_url=image_url,
                         data=data,
                         user_name=session.get('user_name', 'ゲスト'))

def parse_ocr_text(text):
    """OCRテキストから構造化データを抽出"""
    # 簡易的なパース処理
    data = {
        'supplier': '',
        'client': '',
        'date': '',
        'items': [
            {'name': '', 'quantity': '', 'price': '', 'total': ''}
        ],
        'total': ''
    }
    
    lines = text.split('\n')
    for line in lines:
        if '納品先' in line or '納品先' in line:
            data['supplier'] = line.split(':')[-1].strip() if ':' in line else ''
        elif '納品元' in line:
            data['client'] = line.split(':')[-1].strip() if ':' in line else ''
        elif '納品日' in line or '日付' in line:
            data['date'] = line.split(':')[-1].strip() if ':' in line else ''
    
    return data

@app.route('/complete')
def complete():
    """登録完了画面（CSV生成）"""
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    ocr_result = session.get('ocr_result')
    if not ocr_result:
        return redirect(url_for('dashboard'))
    
    # CSVファイル生成
    csv_filename = generate_csv(ocr_result)
    
    return render_template('complete.html',
                         csv_file=csv_filename,
                         user_name=session.get('user_name', 'ゲスト'))

def generate_csv(ocr_result):
    """OCR結果からCSVファイルを生成"""
    data = parse_ocr_text(ocr_result['text'])
    
    # DataFrameの作成
    df = pd.DataFrame({
        '納品先': [data.get('supplier', '')],
        '納品元': [data.get('client', '')],
        '納品日': [data.get('date', '')],
        '納品物': [data['items'][0].get('name', '')],
        '数量': [data['items'][0].get('quantity', '')],
        '単価': [data['items'][0].get('price', '')],
        '金額': [data['items'][0].get('total', '')],
        '合計金額': [data.get('total', '')]
    })
    
    # CSV保存
    csv_filename = f"result_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
    csv_path = os.path.join('temp_results', csv_filename)
    df.to_csv(csv_path, index=False, encoding='utf-8-sig')
    
    return csv_filename

@app.route('/download/<filename>')
def download(filename):
    """CSVファイルのダウンロード"""
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    filepath = os.path.join('temp_results', filename)
    if os.path.exists(filepath):
        return send_file(filepath,
                        as_attachment=True,
                        download_name=filename,
                        mimetype='text/csv')
    else:
        return "File not found", 404

@app.route('/final')
def final():
    """最終完了画面"""
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    return render_template('final.html',
                         user_name=session.get('user_name', 'ゲスト'))

# ========== その他 ==========

@app.route('/health')
def health_check():
    """ヘルスチェック"""
    return jsonify({'status': 'OK', 'timestamp': datetime.now().isoformat()})

if __name__ == '__main__':
    print("=" * 60)
    print("🚀 OCR Webアプリケーションを起動中...")
    print("📍 アクセス先: http://localhost:5001")
    print("⛔ 停止方法: Ctrl+C")
    print("=" * 60)
    print("\n【テストユーザー】")
    print("ID: test")
    print("Password: password123")
    print("=" * 60)
    app.run(debug=True, host='0.0.0.0', port=5001)