from src.model import Model, OPERATIONS
from src.rpc import Client

ENTITY = dict(id=1, ip="127.0.0.1", locale="ru", platform="macOS")
INSTRUCTION = dict(
    id=2, entity=1, argument="{}", description="Example", tags="demo",
    stage="idle", launched=0,
)
REPLY = dict(
    id=3, instruction=2, response="{}", error="", stage="done", cache_hit=0,
)


def demonstrate(model):
    arguments = (
        (ENTITY,), (), (1,), (INSTRUCTION,), (), (2,),
        (REPLY,), (), (3,), (),
    )
    for name, values in zip(OPERATIONS, arguments):
        print(name, getattr(model, name)(*values))
    for name, value in (("get_entity", 999), ("create_entity", ENTITY)):
        try:
            getattr(model, name)(value)
        except Exception as error:
            print(name, type(error).__name__, error)


if __name__ == "__main__":
    demonstrate(Client())
