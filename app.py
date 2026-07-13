import os

import streamlit as st
from dotenv import load_dotenv
from google import genai


MODEL_NAME = "gemini-2.5-flash"
MAX_SCHEMA_CHARACTERS = 10000


def load_api_key() -> str | None:
    """Membaca API key Gemini dari file .env atau environment variable."""
    load_dotenv()
    return os.getenv("GEMINI_API_KEY")


def build_prompt(schema: str, request: str, database_type: str) -> str:
    """Menyusun prompt agar Gemini membuat query SQL yang aman dipelajari."""
    return f"""
Anda adalah asisten SQL untuk programmer pemula hingga intermediate.

Buat query SQL berdasarkan detail berikut:
- Jenis database: {database_type}
- Skema tabel: {schema}
- Kebutuhan query: {request}

Aturan output:
- Berikan query SQL final dalam code block.
- Jelaskan cara kerja query dengan bahasa Indonesia.
- Jika perlu asumsi, tulis asumsi secara eksplisit.
- Jangan membuat query destruktif seperti DROP, DELETE, atau TRUNCATE.
- Tambahkan tips indexing atau optimasi sederhana jika relevan.
"""


def generate_result(api_key: str, prompt: str) -> str:
    """Mengirim prompt ke Gemini dan mengembalikan query SQL."""
    client = genai.Client(api_key=api_key)
    response = client.models.generate_content(model=MODEL_NAME, contents=prompt)
    return response.text or ""


def main() -> None:
    st.set_page_config(page_title="AI SQL Query Generator", page_icon="AI", layout="centered")
    st.title("AI SQL Query Generator")
    st.caption("Buat query SQL dari skema tabel dan kebutuhan analisis.")

    api_key = load_api_key()
    if not api_key:
        st.error("GEMINI_API_KEY belum ditemukan. Buat file .env dari .env.example.")
        st.stop()

    with st.sidebar:
        st.header("Pengaturan")
        database_type = st.selectbox("Jenis database", ["PostgreSQL", "MySQL", "SQLite", "SQL Server"])
        st.info("Model: gemini-2.5-flash")

    with st.form("sql_form"):
        schema = st.text_area("Skema tabel", height=220, placeholder="Contoh: users(id, name, email), orders(id, user_id, total, created_at)")
        request = st.text_area("Kebutuhan query", height=160, placeholder="Contoh: tampilkan total belanja per user bulan ini.")
        submitted = st.form_submit_button("Buat Query SQL")

    if submitted:
        clean_schema = schema.strip()
        clean_request = request.strip()
        if not clean_schema or not clean_request:
            st.warning("Lengkapi skema tabel dan kebutuhan query.")
            st.stop()
        if len(clean_schema) > MAX_SCHEMA_CHARACTERS:
            st.warning(f"Skema terlalu panjang. Maksimal {MAX_SCHEMA_CHARACTERS} karakter.")
            st.stop()
        if len(clean_request) < 15:
            st.warning("Kebutuhan query terlalu pendek. Jelaskan minimal 15 karakter.")
            st.stop()

        prompt = build_prompt(clean_schema, clean_request, database_type)
        with st.spinner("Gemini sedang membuat query SQL..."):
            try:
                result = generate_result(api_key, prompt)
            except Exception as error:
                st.error(f"Terjadi error saat menghubungi Gemini: {error}")
                st.stop()

        if not result.strip():
            st.warning("Gemini tidak mengembalikan query. Coba lagi.")
            st.stop()

        st.subheader("Query SQL")
        st.markdown(result)


if __name__ == "__main__":
    main()
