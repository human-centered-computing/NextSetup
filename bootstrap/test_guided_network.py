import unittest
from guided import choose_pilot_network

class GuidedNetworkTest(unittest.TestCase):
    def test_retries_with_a_different_range_without_removing_networks(self):
        self.assertEqual(str(choose_pilot_network(["10.203.244.128/26", "fd00::/64"])), "10.203.245.0/24")

    def test_rejects_exhausted_range(self):
        with self.assertRaisesRegex(RuntimeError, "No unused network"):
            choose_pilot_network(["10.203.0.0/16"])
