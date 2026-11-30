from src.media_search import MediaSearch, choose_delivery


def main() -> None:
    service = MediaSearch()
    matches = choose_delivery(service.search("underwater science documentary"))
    print({"query": "underwater science documentary", "delivery": matches})


if __name__ == "__main__":
    main()
