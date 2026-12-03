import json
import os
import re
from datetime import date
from pathlib import Path

import streamlit as st
from fpdf import FPDF
from google import genai
from google.genai import errors as genai_errors
from google.genai import types

# Path to static Noto Sans Telugu font for proper Telugu PDF text shaping
FONT_PATH = Path(__file__).parent / "fonts" / "NotoSansTelugu-Regular.ttf"
FALLBACK_MODELS = ("gemini-3.5-flash-lite", "gemini-3.5-flash")

PROMPT_TEMPLATE = """You help Indian citizens write formal complaint letters.
The citizen describes a civic/government problem in Telugu (voice or text), in a Telangana / Andhra Pradesh context.

Return ONLY a JSON object with these keys:
- transcript: what the citizen said, written in Telugu script
- department: the most suitable authority (e.g. Municipal Corporation, Water Board, Electricity Department, Civil Supplies, Police, RTO)
- subject: one-line subject for the letter
- body: the letter body in LANG. Polite and formal. Include the problem, how long it has been going on, its impact, and a clear request with a timeline (for example 7 days). Do NOT invent names, dates, numbers or facts the citizen did not mention. Do not include salutation or sign-off."""


def get_secret(key: str, default: str = "") -> str:
    """Safely read a secret from st.secrets or environment variables."""
    try:
        if key in st.secrets:
            val = str(st.secrets[key]).strip()
            if val:
                return val
    except Exception:
        # st.secrets raises if secrets.toml does not exist locally
        pass
    return os.environ.get(key, default).strip() or default


def clean_json_text(raw_text: str) -> str:
    """Strip optional markdown code fences before parsing JSON."""
    text = raw_text.strip()
    if text.startswith("```"):
        lines = text.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        text = "\n".join(lines).strip()
    return text


def generate_complaint_data(
    api_key: str,
    model_name: str,
    letter_lang: str,
    audio_bytes: bytes | None = None,
    user_text: str | None = None,
) -> dict:
    """Call Gemini API with voice audio or text and return parsed JSON fields."""
    prompt = PROMPT_TEMPLATE.replace("LANG", letter_lang)
    client = genai.Client(api_key=api_key)

    if audio_bytes is not None:
        contents = [
            types.Part.from_bytes(data=audio_bytes, mime_type="audio/wav"),
            prompt,
        ]
    else:
        contents = [f"{prompt}\n\nCitizen complaint:\n{user_text}"]

    config = types.GenerateContentConfig(
        response_mime_type="application/json",
        temperature=0.3,
    )

    models_to_try = [model_name] + [m for m in FALLBACK_MODELS if m != model_name]
    response = None
    last_err: Exception | None = None

    for candidate_model in models_to_try:
        try:
            response = client.models.generate_content(
                model=candidate_model,
                contents=contents,
                config=config,
            )
            break
        except (genai_errors.ClientError, genai_errors.ServerError) as err:
            last_err = err
            # Fall back if model is unavailable (404) or temporarily overloaded (503)
            if err.code in (404, 503):
                continue
            raise

    if response is None:
        raise last_err if last_err is not None else RuntimeError("Gemini request failed.")

    if not response.text:
        raise ValueError("Gemini returned an empty response. Please try again.")

    parsed = json.loads(clean_json_text(response.text))
    if not isinstance(parsed, dict):
        raise ValueError("Expected a JSON object from Gemini.")

    required_keys = ("transcript", "department", "subject", "body")
    for key in required_keys:
        if key not in parsed or not str(parsed[key]).strip():
            raise ValueError(f"Missing expected field '{key}' in AI response.")

    return {k: str(parsed[k]).strip() for k in required_keys}


def format_letter(
    data: dict,
    letter_lang: str,
    sender_name: str,
    sender_address: str,
    sender_phone: str,
) -> str:
    """Assemble the full formal complaint letter with placeholders for empty fields."""
    today_str = date.today().strftime("%d-%m-%Y")

    if letter_lang == "Telugu":
        name = sender_name.strip() or "[మీ పేరు]"
        address = sender_address.strip() or "[మీ చిరునామా]"
        phone = sender_phone.strip() or "[మీ ఫోన్ నంబర్]"
        return (
            f"తేదీ: {today_str}\n\n"
            f"కు,\n"
            f"అధికారి ఇన్‌ఛార్జ్ గారికి,\n"
            f"{data['department']}\n\n"
            f"విషయం: {data['subject']}\n\n"
            f"గౌరవనీయులైన అయ్యా/అమ్మా,\n\n"
            f"{data['body']}\n\n"
            f"ధన్యవాదములతో,\n\n"
            f"ఇట్లు,\n"
            f"{name}\n"
            f"{address}\n"
            f"ఫోన్: {phone}"
        )

    name = sender_name.strip() or "[Your Name]"
    address = sender_address.strip() or "[Your Address]"
    phone = sender_phone.strip() or "[Your Phone Number]"
    return (
        f"Date: {today_str}\n\n"
        f"To,\n"
        f"The Officer In-charge,\n"
        f"{data['department']}\n\n"
        f"Subject: {data['subject']}\n\n"
        f"Respected Sir/Madam,\n\n"
        f"{data['body']}\n\n"
        f"Thanking you,\n\n"
        f"Yours faithfully,\n"
        f"{name}\n"
        f"{address}\n"
        f"Phone: {phone}"
    )


def sanitize_for_helvetica(text: str) -> str:
    """Normalize punctuation and strip unsupported glyphs for core Helvetica font."""
    replacements = {
        "\u2018": "'",
        "\u2019": "'",
        "\u201c": '"',
        "\u201d": '"',
        "\u2013": "-",
        "\u2014": "-",
        "\u2026": "...",
        "\u20b9": "Rs. ",
        "\u00a0": " ",
    }
    for src, dst in replacements.items():
        text = text.replace(src, dst)
    return text.encode("latin-1", errors="replace").decode("latin-1")


# Matches Latin-script runs (words, numbers, basic punctuation) inside Telugu text
LATIN_RUN_RE = re.compile(r"[A-Za-z]+(?:[\s.,:/()\-'\"]+[A-Za-z0-9]+)*")


def write_mixed_telugu_pdf(pdf: FPDF, letter_text: str) -> None:
    """Render Telugu text with HarfBuzz shaping while using Helvetica for Latin runs."""
    for line in letter_text.splitlines():
        if not line.strip():
            pdf.ln(5)
            continue

        pos = 0
        for match in LATIN_RUN_RE.finditer(line):
            if match.start() > pos:
                pdf.set_font("NotoSansTelugu", size=12)
                pdf.set_text_shaping(True)
                pdf.write(8, line[pos : match.start()])

            pdf.set_text_shaping(False)
            pdf.set_font("Helvetica", size=12)
            pdf.write(8, sanitize_for_helvetica(match.group(0)))
            pos = match.end()

        if pos < len(line):
            pdf.set_font("NotoSansTelugu", size=12)
            pdf.set_text_shaping(True)
            pdf.write(8, line[pos:])

        pdf.ln(8)


def build_pdf(letter_text: str, letter_lang: str) -> tuple[bytes, str | None]:
    """
    Generate PDF bytes for the complaint letter.
    Returns (pdf_bytes, warning_message_or_none).
    """
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=18)
    pdf.set_margins(left=18, top=18, right=18)
    pdf.add_page()

    warning_msg = None

    if letter_lang == "Telugu":
        if FONT_PATH.is_file():
            pdf.add_font("NotoSansTelugu", style="", fname=str(FONT_PATH))
            pdf.set_font("NotoSansTelugu", size=12)
            # Enable HarfBuzz text shaping so Telugu conjuncts & vowel signs render cleanly
            pdf.set_text_shaping(True)
            write_mixed_telugu_pdf(pdf, letter_text)
        else:
            warning_msg = (
                "Telugu font file (fonts/NotoSansTelugu-Regular.ttf) is missing. "
                "Falling back to Helvetica; Telugu characters may not display properly in PDF. "
                "You can still download the .txt file with full Telugu text."
            )
            pdf.set_font("Helvetica", size=12)
            pdf.multi_cell(w=0, h=7, text=sanitize_for_helvetica(letter_text))
    else:
        pdf.set_font("Helvetica", size=12)
        pdf.multi_cell(w=0, h=7, text=sanitize_for_helvetica(letter_text))

    return bytes(pdf.output()), warning_msg


def main() -> None:
    st.set_page_config(
        page_title="Telugu Voice Complaint Writer",
        page_icon="📝",
        layout="centered",
    )

    st.title("📝 Telugu Voice Complaint Writer")
    st.caption(
        "తెలుగులో మీ సమస్యను చెప్పండి లేదా టైప్ చేయండి — అధికారిక ఫిర్యాదు లేఖను పొందండి. | "
        "Speak or type a civic problem in Telugu to generate a formal complaint letter."
    )

    # 1. Sender details section
    with st.expander("👤 Your Details (Optional) / మీ వివరాలు", expanded=True):
        sender_name = st.text_input(
            "Full Name / పూర్తి పేరు",
            placeholder="e.g., Srinivas Rao",
        )
        sender_address = st.text_area(
            "Address / చిరునామా",
            placeholder="e.g., H.No 4-2-15, LB Nagar, Hyderabad",
            height=80,
        )
        sender_phone = st.text_input(
            "Phone Number / ఫోన్ నంబర్",
            placeholder="e.g., 9876543210",
        )

    # 2. Letter language selector
    letter_lang = st.radio(
        "Letter Language / లేఖ భాష",
        options=["English", "Telugu"],
        index=0,
        horizontal=True,
    )

    # 3. Voice or text input
    st.subheader("🗣️ Describe Your Problem / మీ సమస్యను వివరించండి")
    audio_value = st.audio_input(
        "Record your voice in Telugu / తెలుగులో మాట్లాడండి"
    )
    text_input = st.text_area(
        "Or type your problem (Telugu or Tenglish) / లేదా ఇక్కడ టైప్ చేయండి",
        placeholder="ఉదా: మా వీధిలో 10 రోజులుగా వీధి దీపం వెలగడం లేదు...",
        height=110,
    )
    st.caption("Tip: You can use voice OR text. If both are provided, the voice recording is used.")

    # 4. Generate button
    if st.button("✨ Generate letter / లేఖను తయారు చేయండి", type="primary", use_container_width=True):
        has_audio = audio_value is not None
        has_text = bool(text_input and text_input.strip())

        if not has_audio and not has_text:
            st.warning("Please record your voice or type your problem before generating a letter.")
        else:
            api_key = get_secret("GEMINI_API_KEY")
            if not api_key or api_key == "your-gemini-api-key-here":
                st.error(
                    "Gemini API key is not configured. Please add `GEMINI_API_KEY` to "
                    "`.streamlit/secrets.toml` (local) or Streamlit Cloud Secrets."
                )
            else:
                model_name = get_secret("GEMINI_MODEL", "gemini-2.5-flash")
                try:
                    with st.spinner("Generating your formal complaint letter..."):
                        audio_bytes = audio_value.getvalue() if has_audio else None
                        result = generate_complaint_data(
                            api_key=api_key,
                            model_name=model_name,
                            letter_lang=letter_lang,
                            audio_bytes=audio_bytes,
                            user_text=text_input.strip() if not has_audio else None,
                        )

                    st.session_state["complaint_result"] = result
                    st.session_state["complaint_lang"] = letter_lang
                    st.session_state["letter_editor"] = format_letter(
                        data=result,
                        letter_lang=letter_lang,
                        sender_name=sender_name,
                        sender_address=sender_address,
                        sender_phone=sender_phone,
                    )
                except json.JSONDecodeError:
                    st.error(
                        "The AI returned an unexpected response format instead of valid JSON. "
                        "Please click Generate letter again."
                    )
                except ValueError as err:
                    st.error(f"Could not process the AI response: {err}")
                except Exception as err:
                    st.error(f"Error connecting to Gemini API: {err}")

    # 5. Output, editable letter, and download buttons
    if "complaint_result" in st.session_state:
        result = st.session_state["complaint_result"]
        active_lang = st.session_state.get("complaint_lang", "English")

        st.divider()
        st.success(f"**Detected Department / సంబంధిత శాఖ:** {result['department']}")

        st.markdown("**Transcript (Telugu) / మీరు చెప్పినది:**")
        st.info(result["transcript"])

        edited_letter = st.text_area(
            "Generated Letter (Editable) / మీ ఫిర్యాదు లేఖ (మార్చుకోవచ్చు)",
            height=360,
            key="letter_editor",
        )

        pdf_bytes, pdf_warning = build_pdf(edited_letter, active_lang)
        if pdf_warning:
            st.warning(pdf_warning)

        col1, col2 = st.columns(2)
        with col1:
            st.download_button(
                label="📄 Download PDF",
                data=pdf_bytes,
                file_name="complaint_letter.pdf",
                mime="application/pdf",
                use_container_width=True,
            )
        with col2:
            st.download_button(
                label="📝 Download .txt",
                data=edited_letter.encode("utf-8"),
                file_name="complaint_letter.txt",
                mime="text/plain",
                use_container_width=True,
            )

    # 6. Footer disclaimer
    st.divider()
    st.caption(
        "⚠️ This is a draft only. Check details before submitting. Not legal advice."
    )


if __name__ == "__main__":
    main()
