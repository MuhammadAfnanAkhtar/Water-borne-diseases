"""Tests for the Disease model.
Covers creation, uniqueness, validation, and status default.
"""

import uuid
from django.test import TestCase
from django.core.exceptions import ValidationError
from apps.diseases.models import Disease

class DiseaseModelTests(TestCase):
    def test_create_basic(self):
        disease = Disease.objects.create(
            code="COVID19",
            name="COVID-19",
            description="Respiratory disease caused by SARS‑CoV‑2",
        )
        self.assertIsInstance(disease.id, uuid.UUID)
        self.assertEqual(disease.code, "COVID19")
        self.assertEqual(disease.name, "COVID-19")
        self.assertTrue(disease.is_active)
        self.assertIsNotNone(disease.created_at)
        self.assertIsNotNone(disease.updated_at)

    def test_code_uniqueness(self):
        Disease.objects.create(code="FLU", name="Influenza")
        with self.assertRaises(Exception):  # IntegrityError from DB
            Disease.objects.create(code="FLU", name="Another Flu")

    def test_code_validation(self):
        disease = Disease(code="", name="No Code")
        with self.assertRaises(ValidationError):
            disease.full_clean()
        disease = Disease(code="A" * 13, name="Too Long Code")
        with self.assertRaises(ValidationError):
            disease.full_clean()

    def test_default_is_active(self):
        disease = Disease.objects.create(code="MERS", name="MERS")
        self.assertTrue(disease.is_active)

    def test_string_representation(self):
        disease = Disease.objects.create(code="EBOV", name="Ebola Virus Disease")
        self.assertEqual(str(disease), "EBOV – Ebola Virus Disease")
