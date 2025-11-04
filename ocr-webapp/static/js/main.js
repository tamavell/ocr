// メインダッシュボードのJavaScript

document.addEventListener('DOMContentLoaded', function() {
    // 要素の取得
    const hamburger = document.getElementById('hamburger');
    const sidebar = document.getElementById('sidebar');
    const selectFileBtn = document.getElementById('selectFileBtn');
    const fileInput = document.getElementById('fileInput');
    const uploadBox = document.querySelector('.upload-box');
    const uploadSection = document.getElementById('uploadSection');
    const csvSection = document.getElementById('csvSection');
    const selectCsvBtn = document.getElementById('selectCsvBtn');
    const csvInput = document.getElementById('csvInput');
    const executeBtn = document.getElementById('executeBtn');
    const loadingModal = document.getElementById('loadingModal');
    const cancelBtn = document.getElementById('cancelBtn');
    const previewSection = document.getElementById('previewSection');
    const previewImg = document.getElementById('previewImg');
    const csvFileName = document.getElementById('csvFileName');

    let selectedFile = null;
    let selectedCsv = null;

    // ハンバーガーメニュー
    hamburger.addEventListener('click', function() {
        sidebar.classList.toggle('active');
    });

    // サイドバーメニュー
    const sidebarItems = document.querySelectorAll('.sidebar-item');
    sidebarItems.forEach(item => {
        item.addEventListener('click', function() {
            sidebarItems.forEach(i => i.classList.remove('active'));
            this.classList.add('active');
            
            // ページ遷移の処理（今は実装なし）
            const page = this.getAttribute('data-page');
            console.log('Navigate to:', page);
        });
    });

    // ファイル選択ボタン
    selectFileBtn.addEventListener('click', function() {
        fileInput.click();
    });

    // ファイル選択時
    fileInput.addEventListener('change', function(e) {
        const file = e.target.files[0];
        if (file) {
            handleFileSelect(file);
        }
    });

    // ドラッグ&ドロップ
    uploadBox.addEventListener('dragover', function(e) {
        e.preventDefault();
        uploadBox.classList.add('dragover');
    });

    uploadBox.addEventListener('dragleave', function(e) {
        e.preventDefault();
        uploadBox.classList.remove('dragover');
    });

    uploadBox.addEventListener('drop', function(e) {
        e.preventDefault();
        uploadBox.classList.remove('dragover');
        
        const files = e.dataTransfer.files;
        if (files.length > 0) {
            handleFileSelect(files[0]);
        }
    });

    // ファイル処理
    function handleFileSelect(file) {
        selectedFile = file;
        
        // プレビュー表示
        const reader = new FileReader();
        reader.onload = function(e) {
            previewImg.src = e.target.result;
        };
        reader.readAsDataURL(file);

        // CSV選択セクションを表示
        csvSection.style.display = 'block';
        previewSection.style.display = 'block';
    }

    // CSVファイル選択
    selectCsvBtn.addEventListener('click', function() {
        csvInput.click();
    });

    csvInput.addEventListener('change', function(e) {
        const file = e.target.files[0];
        if (file) {
            selectedCsv = file;
            csvFileName.textContent = file.name;
        }
    });

    // 実行開始ボタン
    executeBtn.addEventListener('click', function() {
        if (!selectedFile || !selectedCsv) {
            alert('ファイルとCSVフォーマットを選択してください');
            return;
        }

        // ローディング表示
        showLoading();

        // OCR処理の実行
        processOCR();
    });

    // OCR処理
    async function processOCR() {
        const formData = new FormData();
        formData.append('file', selectedFile);
        formData.append('csv_format', selectedCsv);

        try {
            const response = await fetch('/process_ocr', {
                method: 'POST',
                body: formData
            });

            const result = await response.json();

            if (response.ok && result.success) {
                // 成功時は結果画面に遷移
                window.location.href = '/result?id=' + result.result_id;
            } else {
                alert('エラー: ' + (result.error || '処理に失敗しました'));
                hideLoading();
            }
        } catch (error) {
            console.error('Error:', error);
            alert('サーバーとの通信中にエラーが発生しました');
            hideLoading();
        }
    }

    // ローディング表示
    function showLoading() {
        loadingModal.style.display = 'flex';
        
        // プログレスバーのアニメーション
        let progress = 0;
        const progressInterval = setInterval(() => {
            progress += 1;
            document.getElementById('progressText').textContent = progress;
            
            if (progress >= 100) {
                clearInterval(progressInterval);
            }
        }, 100);
    }

    // ローディング非表示
    function hideLoading() {
        loadingModal.style.display = 'none';
    }

    // キャンセルボタン
    cancelBtn.addEventListener('click', function() {
        if (confirm('処理をキャンセルしますか？')) {
            hideLoading();
            // 必要に応じてAPIリクエストをキャンセル
        }
    });
});