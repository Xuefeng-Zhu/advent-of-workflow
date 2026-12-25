import unittest
from main import LETTER, extract_wishes, check_nice_list, assign_gift


class LetterTests(unittest.TestCase):
    def test_sample(self):
        result = assign_gift.__wrapped__(None, check_nice_list.__wrapped__(None, extract_wishes.__wrapped__(None, LETTER)))
        self.assertEqual(result, dict(child="Ada", letterId="L-0042",
                                      wishes=["BIK", "CHM", "PUP"],
                                      niceScore=92, giftCode="GIFT-BIK-0042"))

    def test_catalogue_order(self):
        letter = dict(LETTER, text="PUPPY kite bicycle Kite")
        self.assertEqual(extract_wishes.__wrapped__(None, letter)["wishes"], ["BIK", "KIT", "PUP"])

    def test_threshold(self):
        for score, expected in [(69, "COAL-0042"), (70, "GIFT-KIT-0042")]:
            data = dict(letterId="L-0042", wishes=["KIT"], niceScore=score)
            self.assertEqual(assign_gift.__wrapped__(None, data)["giftCode"], expected)
