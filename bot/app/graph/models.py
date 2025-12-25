from typing import List, Optional, Dict, Any, Literal
from pydantic import BaseModel


class Button(BaseModel):
    text: str
    next_node_id: str


class Node(BaseModel):
    text: str
    type: str = "buttons"  # Default type is "buttons", can also be "question"
    buttons: Optional[List[Button]] = None
    next_node_id: Optional[str] = None  # Used for question nodes to determine where to go after answer
    send_report: bool = False  # Whether to send an admin report when this node is reached


class Graph(BaseModel):
    start_node_id: str
    nodes: Dict[str, Node]