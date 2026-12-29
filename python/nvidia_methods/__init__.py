"""NVIDIA-method adaptation on the repo's ROBUST / PROMISING cells.

Two methods are adapted locally (no GPU, no NVIDIA key):
  1. quantitative-signal-discovery-agent -> closed-loop feature/signal
     discovery with mean daily Rank IC + p-value + multiple-testing control
     (features.py, filters.py)
  2. portfolio-optimization -> Mean-CVaR / Mean-Variance weight optimisation
     with walk-forward rebalancing (portfolio.py)
"""
