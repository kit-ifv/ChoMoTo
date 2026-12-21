from pydantic import BaseModel


class Alias(BaseModel):
    """Alias represents the name of an alternative which can be set manually

    :var name: The Alias of the alternative
    """

    name: str

    def __eq__(self, other):
        return self.name == other.name

    def __hash__(self):
        return hash(self.name)

    @property
    def save_name(self) -> str:
        name = self.name.replace(" ", "_")

        if name.isdigit():
            name = f"alt_{name}"

        return name
