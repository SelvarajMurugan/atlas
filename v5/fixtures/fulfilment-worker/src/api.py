from flask import Flask
import requests
app = Flask(__name__)
@app.post('/fulfil')
def fulfil():
    return requests.post('https://example.test/billing/invoice')
