from fastapi import FastAPI

#Creates application object, which Uvicorn looks for
app = FastAPI(title="TicketHound API")

#This is what executes when a HTTP GET request is made to the root URL
@app.get("/")
def hello() -> dict[str, str]:
    return {"message": "Hello from TicketHound"}

#This is what executes when a HTTP GET request is made to the health URL
@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}