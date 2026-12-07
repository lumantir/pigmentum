"""Pigmentum: let any AI use Canva. You approve.

A small proxy between any MCP client and Canva's official MCP server. It checks every Canva
action against rules you write: new designs go through, but saving over a design, deleting
pages, commenting and publishing wait for a person. No answer means no.
"""

__version__ = "0.2.0"
