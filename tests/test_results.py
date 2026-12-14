"""Tests for Step 8: the CRM contact list. Run:  pytest"""
import pandas as pd

from pipeline.results import contact_list


def master(*rows):
    """rows: (customer_id, phone, review_pending)"""
    df = pd.DataFrame(rows, columns=["customer_id", "phone", "review_pending"])
    return df.assign(name="ร้านทดสอบ", province="กรุงเทพมหานคร", in_erp=True, in_pos=False, in_line=False,
                     channels=1)


def test_contact_list_keeps_only_callable_settled_customers():
    contacts = contact_list(master(("C2", "0812345678", False),
                                   ("C1", "0899999999", False),
                                   ("C3", None, False),            # no phone: cannot call
                                   ("C4", "0811111111", True)))     # match waiting: may still change
    assert list(contacts["customer_id"]) == ["C1", "C2"]


def test_contact_list_has_one_row_per_customer():
    contacts = contact_list(master(("C1", "0812345678", False), ("C2", "0812345678", False)))
    assert contacts["customer_id"].is_unique
