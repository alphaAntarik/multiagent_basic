import requests
def main():
    URL = "http://localhost:8000/chat"


    while True:
        q = input("You: ")
        if q.lower() == "exit":
            break

        res = requests.post(URL, json={"message": q})
        print("Bot:", res.json()["response"], "\n")



if __name__ == "__main__":
    main()
