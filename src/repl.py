import code

from src.model import Model, OPERATIONS


def main():
    model = Model()
    namespace = {name: getattr(model, name) for name in OPERATIONS}
    caption = "Operations: " + ", ".join(OPERATIONS)
    code.interact(banner=caption, local=namespace)


if __name__ == "__main__":
    main()
