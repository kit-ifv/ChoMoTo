from pydantic import BaseModel


class Label(BaseModel):
    """Label represents the label of an influence factor which can be assigned to
    alternative_specific influence factors to group them together.

    :var name: The name of the label.
    :var regex: The regex that is used to assign the label to influence factors.
    """

    name: str
    regex: str

    def __hash__(self):
        return hash(self.name)

    def __eq__(self, other):
        return self.name == other.name
