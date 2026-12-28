"""
============================================================================
Application Bootstrap Layer

Provides the application entry point for the Multi-Agent GraphRAG Platform.

This package initializes the complete runtime environment required by the
platform including configuration, infrastructure services, AI components
and application lifecycle management.

Modules
-------
• config.py
• main.py

Initializes
-----------
• Configuration
• Logging
• Langfuse
• Neo4j
• Milvus
• NAMS
• MCP SDK
• Google ADK Agents
• Orchestration Layer

Design Goal
-----------
Provide a clean application bootstrap process while keeping business
logic separated from infrastructure initialization.
============================================================================
"""

import logging

# 1. Setup Root Platform Logging Environment Trace Footprints
logger = logging.getLogger("GraphRAG.App")
logger.setLevel(logging.INFO)

# 2. Package Level Global Manifest Properties
__version__ = "1.0.0"
__runtime_status__ = "uninitialized"

# Module Subcomponent Registration & Verification
try:
    # Explicitly links the core pipeline blocks matching the physical disk tree layout
    from .config import Settings, settings
    from .main import run_application_bootstrap
    
except ImportError:
    logger.exception(
        "Critical Infrastructure Fault: Failed to initialize application bootstrap submodules "
        "within the app namespace. Verify workspace path consistency."
    )

# -----------------------------------------------------------------------------
# Public API Surface Export Matrix
# -----------------------------------------------------------------------------

__all__ = [
    # Configuration Singletons
    "Settings",
    "__runtime_status__",
    # Metadata & Base Engine Configs
    "__version__",
    "logger",
    # Core Entry Executables
    "run_application_bootstrap",
    "settings",
]