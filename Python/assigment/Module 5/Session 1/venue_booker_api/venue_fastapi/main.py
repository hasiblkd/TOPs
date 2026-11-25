from fastapi import FastAPI

app = FastAPI()


@app.get("/cities")
def get_cities():

    cities = [
        {
            "name": "Surat",
            "state": "Gujarat",
            "venue_count": 12
        },
        {
            "name": "Ahmedabad",
            "state": "Gujarat",
            "venue_count": 18
        },
        {
            "name": "Mumbai",
            "state": "Maharashtra",
            "venue_count": 30
        },
        {
            "name": "Jaipur",
            "state": "Rajasthan",
            "venue_count": 8
        },
        {
            "name": "Delhi",
            "state": "Delhi",
            "venue_count": 25
        },
        {
            "name": "Bengaluru",
            "state": "Karnataka",
            "venue_count": 15
        }
    ]

    return cities