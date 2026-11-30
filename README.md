# Generateur de QR de paiement (style Simple)

    pip install -r requirements.txt
    streamlit run app.py

- Logo : deposer `assets/logo_simple.png` (ou le charger dans la barre laterale).
- Acces protege : definir `APP_PASSWORD` (variable d'environnement ou `.streamlit/secrets.toml`).
- CLI toujours disponible : `python3 qr_simple.py "Tarik" "Irrou" 007780000663230040276076`
