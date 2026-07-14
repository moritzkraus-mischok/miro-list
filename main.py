import keyring
import os
import requests
import csv

from utils import nested_value

def get_api_key():
    key = os.getenv("MIRO_API_KEY") or keyring.get_password("miro.com", "MIRO_API_KEY")
    if not key:
        raise Exception("MIRO_API_KEY not defined")
    
    return key 

def fetch_boards():
    headers = {"Authorization": f"Bearer {get_api_key()}"}
    boards = []
    limit = 50
    offset = 0

    session = requests.Session()

    while True:
        url = f"https://api.miro.com/v2/boards?limit={limit}&offset={offset}"

        try:
            response = session.get(url, headers=headers)
            response.raise_for_status()
            data = response.json()
        except requests.RequestException as e:
            print(f"API error: {e}")
            return []

        page_boards = data.get("data", [])
        boards.extend(page_boards)
        print(f"Fetched {len(page_boards)} boards (total: {len(boards)})")
        if len(page_boards) < limit:
            break
        offset += limit

    return boards

def write_csv(boards):
    with open("boards.csv", "w", newline="") as file:
        w = csv.DictWriter(file, fieldnames=["id", "name", "team", "author", "viewLink", "createdAt"])
        w.writeheader()
        for b in boards:
            w.writerow({
                "id": b.get("id", ""),
                "name": b.get("name", ""),
                "team": nested_value(b, "team", "name"),
                "author": nested_value(b, "owner", "name"),
                "viewLink": b.get("viewLink", ""),
                "createdAt": b.get("createdAt", "")
            })


def main():
    boards = fetch_boards()
    write_csv(boards)
    print(f"{len(boards)} Boards exportiert")


if __name__ == "__main__":
    main()
