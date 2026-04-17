from django.test import SimpleTestCase

from skill_matcher import recommend_tutors


class RecommendTutorsTest(SimpleTestCase):
	def test_recommend_tutors_returns_list(self):
		"""Basic smoke test: function returns a list and entries have expected keys."""
		tutors = recommend_tutors("Python", "unknown@example.com", top_n=2)
		self.assertIsInstance(tutors, list)
		self.assertLessEqual(len(tutors), 2)
		if tutors:
			first = tutors[0]
			self.assertIn("name", first)
			self.assertIn("email", first)
			self.assertIn("final_score", first)

	def test_recommend_tutors_with_known_email(self):
		"""Ensure calling with a learner email present in dataset works and doesn't raise."""
		# use an email known to be in the dataset (non-destructive read-only)
		tutors = recommend_tutors("ReactJS", "mark91@vvce.ac.in", top_n=3)
		self.assertIsInstance(tutors, list)
