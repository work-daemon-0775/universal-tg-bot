from typing import List
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from app.graph.models import Button as GraphButton


def create_inline_keyboard(buttons: List[GraphButton]) -> InlineKeyboardMarkup:
    """Create an inline keyboard from graph buttons."""
    # In aiogram 3.x, we need to create a list of lists for inline_keyboard
    keyboard_buttons = []
    
    for button in buttons:
        # Each row is a list of InlineKeyboardButton objects
        keyboard_buttons.append([
            InlineKeyboardButton(
                text=button.text,
                callback_data=button.next_node_id
            )
        ])
    
    # Create the keyboard with the proper structure
    keyboard = InlineKeyboardMarkup(inline_keyboard=keyboard_buttons)
    
    return keyboard