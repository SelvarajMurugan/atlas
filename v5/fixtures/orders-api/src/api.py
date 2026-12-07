from fastapi import FastAPI
import requests
app = FastAPI()
@app.post('/orders')
def create_order():
    return requests.post('https://example.test/fulfil')
