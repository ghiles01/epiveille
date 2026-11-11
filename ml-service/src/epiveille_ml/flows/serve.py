"""Point d'entrée du worker : déclare les flows auprès de Prefect, puis attend les exécutions."""

from prefect import serve

from epiveille_ml.flows.hello import hello


def main() -> None:
    """Chaque nouveau flow est ajouté à cette liste."""
    serve(
        hello.to_deployment(name="hello"),
    )


if __name__ == "__main__":
    main()
