import unittest
from forecast import demand, evaluate, order


class TestForecast(unittest.TestCase):
    def test_empirical_optimum(self):
        values = [1, 2, 3, 5, 6, 7, 8, 10]
        history = [99] * 7 + sum(([x] + [99] * 6 for x in values), [])
        for shortage in (1, 3, 10):
            def loss(q):
                return sum(max(q-x, 0) + shortage * max(x-q, 0) for x in values)
            self.assertEqual(order(history, shortage), min(range(101), key=loss))

    def test_history_and_cost(self):
        seen = []
        def fixed(history):
            seen.append(history)
            return 5
        self.assertEqual(evaluate([2, 3, 9], fixed, 1), (2, 4, 14))
        self.assertEqual(seen, [[2], [2, 3]])

    def test_demo(self):
        data = list(demand())
        self.assertLess(evaluate(data, order)[2], evaluate(data, lambda h: h[-7])[2])
