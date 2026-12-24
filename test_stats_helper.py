"""Unittest wrapper around stats_helper.run_self_tests().

Run:  python3 -m unittest test_stats_helper -v     (from this directory)
The substantive tests (synthetic data with known effects, hand-checked Holm /
Wilcoxon / sign-flip values, clustered-vs-iid width behaviour, loader
validation) live in stats_helper.run_self_tests so they also run via
`python3 stats_helper.py --self-test` with no test framework.
"""

import unittest

import stats_helper


class TestStatsHelper(unittest.TestCase):
    def test_self_tests(self):
        passed = stats_helper.run_self_tests()
        self.assertEqual(len(passed), 12)


if __name__ == "__main__":
    unittest.main()
