"""The shape of the values a settings import accepts for a field."""

from enum import Enum


class ImportFieldKind(Enum):
    """Shape of an accepted value space; decides parse, clamp, and the bad-type wording."""

    FLOAT_RANGE = "float"
    INT_RANGE = "int"
    BOOL = "bool"
    ENUM = "enum"
    STRING = "string"
    NUMBER_LIST = "number_list"
    TEXT_LIST = "text_list"
