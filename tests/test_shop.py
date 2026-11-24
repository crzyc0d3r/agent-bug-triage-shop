import json
import threading
import unittest
from urllib.error import HTTPError
from urllib.request import urlopen

from http.server import ThreadingHTTPServer
from tinyshop.orders import ORDERS, Order, page_orders, regression_report
from tinyshop.web import Handler, render_page


class PaginationTests(unittest.TestCase):
    def test_boundary_order_is_not_repeated(self):
        first, second = page_orders(1), page_orders(2)
        first_ids = [item["id"] for item in first["items"]]
        second_ids = [item["id"] for item in second["items"]]
        self.assertEqual(first_ids[-1], 1015)
        self.assertEqual(second_ids[0], 1016)
        self.assertFalse(set(first_ids) & set(second_ids))

    def test_all_page_sizes_cover_every_order_exactly_once(self):
        for size in range(1, 101):
            with self.subTest(size=size):
                first = page_orders(1, size)
                ids = [item["id"] for p in range(1, first["pages"] + 1)
                       for item in page_orders(p, size)["items"]]
                self.assertEqual(ids, [order.id for order in ORDERS])
                self.assertEqual(len(ids), len(set(ids)))

    def test_last_page_and_empty_dataset(self):
        self.assertEqual(len(page_orders(3)["items"]), 7)
        self.assertEqual(page_orders(1, orders=())["items"], [])
        self.assertEqual(page_orders(1, orders=())["pages"], 1)

    def test_invalid_inputs(self):
        for page, size in [(0, 15), (-1, 15), (4, 15), (True, 15),
                           (1, 0), (1, 101), (1, True), (1.5, 15), (1, 2.1)]:
            with self.subTest(page=page, size=size), self.assertRaises(ValueError):
                page_orders(page, size)

    def test_synthetic_reproduction_and_fixed_invariant(self):
        result = regression_report()
        self.assertEqual(result["seeded_overlap"], [1015])
        self.assertEqual(result["fixed_count"], 37)
        self.assertEqual(result["unique_count"], 37)
        self.assertTrue(result["complete_and_ordered"])

    def test_html_escapes_customer(self):
        data = page_orders(1, orders=(Order(1, '<script>alert(1)</script>', 120, 'Paid'),))
        html = render_page(data)
        self.assertNotIn('<script>', html)
        self.assertIn('&lt;script&gt;', html)


class WebTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base = f"http://127.0.0.1:{cls.server.server_port}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=2)

    def test_api_matches_dashboard_page_boundary(self):
        with urlopen(self.base + '/api/orders?page=2') as response:
            self.assertEqual(response.status, 200)
            data = json.load(response)
        self.assertEqual(data['items'][0]['id'], 1016)
        with urlopen(self.base + '/?page=2') as response:
            html = response.read().decode()
        self.assertIn('#1016</td>', html)
        self.assertNotIn('#1015</td>', html)

    def test_invalid_queries_have_clear_json_errors(self):
        for query in ('page=0', 'page=4', 'page=abc', 'per_page=101',
                      'page=', 'page=1&page=2', 'unknown=1', 'page=<script>'):
            with self.subTest(query=query), self.assertRaises(HTTPError) as caught:
                urlopen(self.base + '/api/orders?' + query)
            self.assertEqual(caught.exception.code, 400)
            self.assertIn('error', json.load(caught.exception))

    def test_workflow_and_regression_routes(self):
        with urlopen(self.base + '/workflow') as response:
            self.assertIn('not a recording', response.read().decode())
        with urlopen(self.base + '/api/regression') as response:
            self.assertTrue(json.load(response)['complete_and_ordered'])

    def test_unknown_route(self):
        with self.assertRaises(HTTPError) as caught:
            urlopen(self.base + '/missing')
        self.assertEqual(caught.exception.code, 404)


if __name__ == '__main__':
    unittest.main()
