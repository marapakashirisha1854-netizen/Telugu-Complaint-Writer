# Telugu Voice Complaint Writer — Hackathon Presentation

---

## Slide 1: Problem
**The Civic Grievance Gap for Everyday Citizens**
- Millions of rural families, senior citizens, and tenants in **Telangana & Andhra Pradesh** face daily civic issues: broken streetlights, inflated electricity bills, ration discrepancies, water shortages.
- Most citizens can explain the issue clearly in **spoken Telugu**, but struggle to draft a **formal English or Telugu complaint letter**.
- They don't know which department to address, how to structure the letter, or how to format it for municipal/government portals or offices.
- Result: valid complaints go unreported or get delayed.

---

## Slide 2: Solution
**Telugu Voice Complaint Writer**
- A mobile-first web app where a citizen simply **speaks (or types) their issue in Telugu**—even in everyday conversational language or Tenglish.
- **Single-step AI pipeline** automatically:
  1. Transcribes what the citizen said into clean Telugu script.
  2. Identifies the right government authority (e.g., Municipal Corporation, Electricity Department, Civil Supplies, Water Board).
  3. Drafts a polite, formal complaint letter in **English or Telugu** without inventing facts.
- Citizens can review, edit, and download the letter immediately as a **print-ready PDF** or **text file**.

---

## Slide 3: Live Demo
**From Voice to Formal PDF in Under 10 Seconds**
1. Open the app on a phone browser.
2. Optionally enter Name, Address, and Phone (empty fields become clean placeholders like `[Your Name]`).
3. Choose **English** or **Telugu** letter output.
4. Tap the mic and speak in Telugu (e.g., *"Maa veedhi lo street light 10 rojula nundi veliganivvatledu"*).
5. Tap **Generate letter** → see the detected department, Telugu transcript, and editable formal letter.
6. Tap **Download PDF** → ready to print, attach to WhatsApp, or upload to a grievance portal.

---

## Slide 4: Tech Stack
**Simple, Fast, Zero-Bloat Architecture**
- **Frontend & Hosting**: Python + **Streamlit (`>=1.40`)** with native `st.audio_input` for mobile mic capture, deployed on **Streamlit Community Cloud**.
- **AI Engine**: **Google Gemini API (`google-genai` SDK, `gemini-2.5-flash`)** — one unified multimodal model handles Telugu speech understanding, classification, translation, and structured JSON letter generation (no separate Whisper pipeline needed).
- **PDF Rendering**: **`fpdf2` + `uharfbuzz`** with static **Noto Sans Telugu** font shaping so Telugu conjuncts and vowel signs render accurately with zero broken boxes.

---

## Slide 5: Impact
**Empowering Citizens Where They Are**
- **Accessibility**: Works for elderly citizens and non-English speakers who are comfortable speaking Telugu on a phone.
- **Accuracy & Trust**: Grounded prompting ensures zero hallucinated dates, names, or facts, and keeps a human-in-the-loop editable preview + disclaimer.
- **Cost & Speed**: Lightweight architecture runs on free/low-cost cloud tiers and produces ready-to-submit letters in seconds—bridging the last mile between citizens and local governance.

---

## Slide 6: Future Scope
**Scaling Beyond the Hackathon**
1. **More Regional Languages**: Expand to **Hindi, Tamil, Kannada, and Marathi** with native script PDF support.
2. **WhatsApp Bot Integration**: Let citizens send a Telugu voice note on WhatsApp and receive the formatted PDF letter directly in chat.
3. **Complaint Tracking & Reminders**: Save reference numbers locally or in user accounts and remind citizens after the 7-day timeline.
4. **Direct Portal Submission**: Pre-fill or route complaints directly to state grievance portals (e.g., Prajavani / Spandana / GHMC / TGSPDCL).

---

## 30-Second Demo Script
> "Imagine a senior citizen in Warangal whose streetlight has been out for 10 days. She can't easily type a formal English letter. With **Telugu Voice Complaint Writer**, she just opens this link on her phone, taps the microphone, and speaks naturally in Telugu: *'మా వీధిలో 10 రోజులుగా వీధి దీపం వెలగడం లేదు.'*
>
> In one click, Gemini understands her Telugu audio, detects the **Municipal Corporation**, shows her the Telugu transcript to verify, and writes a complete, formal complaint letter in English or Telugu—without making up any fake details. She can edit it right here and download a cleanly shaped Telugu or English **PDF** ready to submit. One simple voice note, zero paperwork barriers."

---

## 3 Likely Judge Questions & Short Answers

**Q1: Why didn't you use a separate Speech-to-Text model like Whisper before the LLM?**  
**A:** Gemini (`gemini-2.5-flash`) natively understands Telugu audio end-to-end and outputs structured JSON in one API call. That eliminates extra latency, reduces failure points on rural/accented Telugu, and keeps the deployment lightweight enough for Streamlit Community Cloud without needing GPU servers.

**Q2: How do you prevent the AI from hallucinating fake facts in an official government complaint?**  
**A:** We set `temperature=0.3`, enforce structured JSON output, explicitly instruct the model *not* to invent names, dates, or numbers, insert explicit `[Your Name]` placeholders for missing sender info, and always present the full letter in an editable preview with a clear draft disclaimer before download.

**Q3: Why did you use `uharfbuzz` with `fpdf2` instead of a standard PDF library?**  
**A:** Telugu is a complex Brahmic script with conjunct consonants and vowel modifiers. Standard PDF libraries break Telugu words into disconnected glyphs or missing boxes. Pairing `fpdf2` with `uharfbuzz` (`set_text_shaping(True)`) and a static Noto Sans Telugu TTF ensures proper HarfBuzz shaping so every Telugu letter prints cleanly.
