import os
import yaml
from typing import Dict, Set, List
import logging

from app.graph.models import Graph, Node, Button

logger = logging.getLogger(__name__)


def load_graph(file_path: str) -> Graph:
    """Load and validate the dialogue graph from YAML file."""
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"Graph file not found: {file_path}")
    
    try:
        with open(file_path, 'r', encoding='utf-8') as file:
            data = yaml.safe_load(file)
        
        graph = Graph.model_validate(data)
        validate_graph(graph)
        return graph
    
    except yaml.YAMLError as e:
        logger.error(f"Error parsing YAML: {e}")
        raise ValueError(f"Invalid YAML format: {e}")
    
    except Exception as e:
        logger.error(f"Error loading graph: {e}")
        raise ValueError(f"Failed to load graph: {e}")


def validate_graph(graph: Graph) -> None:
    """Validate the graph structure."""
    # Check if start node exists
    if graph.start_node_id not in graph.nodes:
        raise ValueError(f"Start node '{graph.start_node_id}' not found in nodes")
    
    # Check if all next_node_ids point to existing nodes
    all_node_ids = set(graph.nodes.keys())
    referenced_node_ids = set()
    
    for node_id, node in graph.nodes.items():
        # For button nodes, check all button next_node_ids
        if node.type == "buttons" and node.buttons:
            for button in node.buttons:
                referenced_node_ids.add(button.next_node_id)
        
        # For question nodes, check next_node_id
        elif node.type == "question" and node.next_node_id:
            referenced_node_ids.add(node.next_node_id)
        
        # Validate node structure based on type
        if node.type == "buttons" and not node.buttons:
            logger.warning(f"Node '{node_id}' has type 'buttons' but no buttons defined")
        
        if node.type == "question" and not node.next_node_id:
            logger.warning(f"Node '{node_id}' has type 'question' but no next_node_id defined")
    
    missing_nodes = referenced_node_ids - all_node_ids
    if missing_nodes:
        raise ValueError(f"Referenced nodes not found: {', '.join(missing_nodes)}")
    
    # Identify terminal nodes (nodes without transitions)
    terminal_nodes = []
    for node_id, node in graph.nodes.items():
        if node.type == "buttons" and (not node.buttons or len(node.buttons) == 0):
            terminal_nodes.append(node_id)
        elif node.type == "question" and not node.next_node_id:
            terminal_nodes.append(node_id)
    
    if not terminal_nodes:
        logger.warning("No terminal nodes found in the graph")
    
    logger.info(f"Graph validated successfully. Found {len(graph.nodes)} nodes, {len(terminal_nodes)} terminal nodes.")


def is_terminal_node(graph: Graph, node_id: str) -> bool:
    """Check if a node is terminal (has no transitions)."""
    node = graph.nodes.get(node_id)
    if not node:
        return True
    
    if node.type == "buttons":
        return not node.buttons or len(node.buttons) == 0
    elif node.type == "question":
        return not node.next_node_id
    
    return True