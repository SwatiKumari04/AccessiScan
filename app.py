from flask import Flask, render_template, request, jsonify
from checker import fetch_page, run_checks

app = Flask(__name__)

@app.route("/")
def home():
    return render_template("index.html")

@app.route("/scan", methods=["POST"])
def scan():
    url = request.form.get("url", "").strip()
    html = request.form.get("html", "").strip()

    if url:
        page, err = fetch_page(url)
        if err:
            return jsonify({"error": err})
        return jsonify(run_checks(page))
    elif html:
        return jsonify(run_checks(html))
    else:
        return jsonify({"error": "Give a URL or paste HTML"})

@app.route("/demo")
def demo():
    # sample page with accessibility problems for testing
    sample = """
    <html>
    <body>
        <img src="banner.jpg">
        <img src="pic.png" alt="image">
        <h1>Hello</h1>
        <h3>Skipped h2</h3>
        <form>
            <input type="text" name="email">
            <input type="password" name="pass">
        </form>
        <a href="/page"></a>
        <a href="/about">click here</a>
        <table><tr><td>Name</td><td>Age</td></tr></table>
        <p>This is some sample text to test readability.
        The quick brown fox jumps over the lazy dog.
        Accessibility means making websites usable for everyone
        including people with disabilities. Good design helps
        all users not just some. Everyone deserves equal access.</p>
    </body>
    </html>
    """
    return jsonify(run_checks(sample))

if __name__ == "__main__":
    app.run(debug=True)
