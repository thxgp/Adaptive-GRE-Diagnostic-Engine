"""Tests for the curated GRE resource map."""

from app.services.resource_map import get_resources_for_topic, GRE_RESOURCES


class TestResourceMap:
    """Test resource map coverage and retrieval."""

    def test_all_seed_topics_have_resources(self):
        """Every topic in the question bank must have curated resources."""
        seed_topics = ["Algebra", "Vocabulary", "Geometry", "Data Interpretation", "Reading Comprehension"]
        for topic in seed_topics:
            assert topic in GRE_RESOURCES, f"Missing resources for topic: {topic}"
            assert len(GRE_RESOURCES[topic]) >= 3, f"Need at least 3 resources for: {topic}"

    def test_get_resources_returns_list(self):
        resources = get_resources_for_topic("Algebra")
        assert isinstance(resources, list)
        assert len(resources) == 3

    def test_get_resources_limit(self):
        resources = get_resources_for_topic("Algebra", limit=2)
        assert len(resources) == 2

    def test_unknown_topic_falls_back_to_general(self):
        resources = get_resources_for_topic("Nonexistent Topic")
        assert isinstance(resources, list)
        assert len(resources) > 0
        general = get_resources_for_topic("General")
        assert resources[0]["title"] == general[0]["title"]

    def test_each_resource_has_required_fields(self):
        required = {"title", "url", "type", "description"}
        for topic, resources in GRE_RESOURCES.items():
            for r in resources:
                missing = required - r.keys()
                assert not missing, f"Resource in '{topic}' missing fields: {missing}"

    def test_all_urls_are_https(self):
        for topic, resources in GRE_RESOURCES.items():
            for r in resources:
                assert r["url"].startswith("https://"), f"Non-HTTPS URL in '{topic}': {r['url']}"
