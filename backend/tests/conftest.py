import pytest
from django.core.management import call_command
from rest_framework.test import APIClient


@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture
def seeded_db(db):
    call_command("seed_platform", "--with-demo-accounts")
    return True
