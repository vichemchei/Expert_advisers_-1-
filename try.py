import requests

def is_news_time():
    YOUR_API_KEY = 'IE8F29fL.RoAXCv6XOM63rr693i06m93B3QdN9b80'
    url: str = "https://www.jblanked.com/news/api/mql5/calendar/today/"
    headers = {
    "Content-Type": "application/json",
    "Authorization": f"Api-Key {YOUR_API_KEY}",
    }
    response = requests.get(url, headers=headers)

    if response.status_code == 200:
        data = response.json()
        print(data)
        print(data[0]["Name"])
    else:
        print(f"Error: {response.status_code}")
        print(response.json())

is_news_time()