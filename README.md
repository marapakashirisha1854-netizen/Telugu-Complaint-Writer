# Telugu Voice Complaint Writer

A simple, mobile-friendly web app where citizens in Telangana and Andhra Pradesh can **speak** or **type** a civic/government problem in Telugu, and AI generates a formal complaint letter addressed to the right department. Users can edit the letter and download it as a **PDF** or **.txt** file.

## Features
- **Voice or Text Input**: Record Telugu speech directly from your phone/computer mic (`st.audio_input`) or type in Telugu / Tenglish.
- **Smart Department Detection**: Automatically identifies the appropriate authority (e.g., Municipal Corporation, Electricity Department, Water Board, Civil Supplies, Police, RTO).
- **Bilingual Output**: Generate formal complaint letters in **English** (default) or **Telugu**.
- **Editable Draft**: Review the Telugu transcript and customize the generated letter before downloading.
- **Clean PDF & Text Export**: Uses `fpdf2` + `uharfbuzz` with the static `NotoSansTelugu-Regular.ttf` font so Telugu conjuncts and vowel signs render properly without broken boxes.

## Project Structure
```
telugu-complaint-writer/
├── app.py
├── requirements.txt
├── fonts/
│   └── NotoSansTelugu-Regular.ttf
├── .streamlit/
│   └── secrets.toml.example
├── .gitignore
├── README.md
└── PRESENTATION.md
```

## Run Locally

1. **Clone or open the project folder**:
   ```bash
   cd telugu-complaint-writer
   ```

2. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Add your Gemini API key**:
   Copy `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml` and paste your Google AI Studio API key:
   ```toml
   GEMINI_API_KEY = "your-actual-gemini-api-key"
   GEMINI_MODEL = "gemini-2.5-flash"
   ```
   *(Never commit `.streamlit/secrets.toml` to GitHub—it is listed in `.gitignore`.)*

4. **Start the app**:
   ```bash
   streamlit run app.py
   ```

## Deploy to Streamlit Community Cloud

1. Push this project to a public GitHub repository (e.g. `telugu-complaint-writer`).
2. Go to [share.streamlit.io](https://share.streamlit.io/) and sign in with GitHub.
3. Click **Create app** (or **New app**) and select:
   - **Repository**: `<your-username>/telugu-complaint-writer`
   - **Branch**: `main`
   - **Main file path**: `app.py`
4. Open **Advanced settings > Secrets** and add:
   ```toml
   GEMINI_API_KEY = "your-actual-gemini-api-key"
   ```
   *(Optional: add `GEMINI_MODEL = "gemini-2.5-flash"`)*
5. Click **Deploy!**

## Disclaimer
This app generates draft complaint letters only. Check all details before submitting to any authority. Not legal advice.
