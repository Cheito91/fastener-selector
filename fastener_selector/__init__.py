"""
fastener_selector
=================

Engineering tool for systematic fastener selection in accordance with international
standards (ISO 898-1/2, ASTM A307/A325/A490/F3125, SAE J429, DIN/EN).

Modules
-------
core        : Data models, constants, exceptions.
standards   : Standards registry and property-class data.
materials   : Material mechanical properties, corrosion and temperature effects.
calculations: Thread geometry, strength, preload, fatigue, joint mechanics.
selection   : Selection engine, filters, and report generation.
cli         : Command-line interface built with Typer and Rich.
"""

__version__ = "1.0.0"
__author__ = "DEEP_MACHINA Engineering"
__license__ = "MIT"
