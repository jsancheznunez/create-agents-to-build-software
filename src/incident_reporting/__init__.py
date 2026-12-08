"""Incident reporting prototype: a Django modular monolith (ADR-001).

This module must not import Django: ``incident_reporting.bootstrap`` runs before Django is set up.
"""
