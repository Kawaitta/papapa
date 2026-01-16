import asyncio
import nest_asyncio
from flask import Flask, request, jsonify
from playwright.async_api import async_playwright

nest_asyncio.apply()

app = Flask(__name__)

def contains_forbidden_tag(text: str) -> bool:
    text = text.lower()
    return "<video" in text or "<img" in text

async def extract_video_src(url: str):
    async with async_playwright() as p:
        browser = await p.firefox.launch(headless=True)

        page = await browser.new_page()
        await page.goto(url, wait_until="networkidle")

        # Tunggu sampai video ATAU img muncul
        await page.wait_for_function("""
            () => document.querySelector('video') || document.querySelector('img')
        """, timeout=5000)

        video_src = await page.evaluate("""
            () => {
                const video = document.querySelector('video');
                if (video && video.src) return video.src;

                const img = document.querySelector('img');
                if (img && img.src) return img.src;

                return null;
            }
        """)

        await browser.close()

        if not video_src:
            raise Exception("Video atau gambar tidak ditemukan")

        if video_src.startswith("blob:"):
            raise Exception("Blob URL tidak didukung")

        return video_src

@app.route("/extract", methods=["POST"])
def extract():
    data = request.get_json(silent=True)

    if not data or "url" not in data:
        return jsonify({"error": "URL wajib diisi"}), 400

    url = data["url"]

    if contains_forbidden_tag(url):
        return jsonify({
            "error": "Tag <video> atau <img> tidak diperbolehkan"
        }), 403

    try:
        video_src = asyncio.run(extract_video_src(url))
        return jsonify({
            "video_src": video_src
        })

    except Exception as e:
        return jsonify({
            "error": str(e)
        }), 500

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
