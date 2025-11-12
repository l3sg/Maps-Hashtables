#!/usr/bin/env python3
"""
Single-file Course Schedule System

Run:
    python schedule_system.py --csv "STEM - Summer 2022 Schedule of Classes as of 05-02-22.csv"

What this demonstrates:
- @dataclass for structured records (ScheduleItem)
- Dictionary (hash table) for O(1) average insert/lookup in Schedule
- CSV loading with csv.DictReader
- Search/filter via list comprehensions (by subject, subject+catalog, instructor)
"""

from dataclasses import dataclass
from typing import Dict, Iterable, List, Optional
import argparse
import csv


# ----------------------------- Data Model ----------------------------- #
@dataclass(frozen=True)
class ScheduleItem:
    subject: str
    catalog: str
    section: str
    component: str
    session: str
    units: int
    totenrl: int
    capenrl: int
    instructor: str  # e.g., 'Last, First ...'

    def key(self) -> str:
        """Unique key for hash-table storage."""
        return f"{self.subject}_{self.catalog}_{self.section}"

    @staticmethod
    def header() -> str:
        return (
            f"{'Subject':<7} {'Catalog':<7} {'Section':<8} {'Component':<10} "
            f"{'Session':<6} {'Units':>5} {'TotEnrl':>7} {'CapEnrl':>7} {'Instructor'}"
        )

    def pretty(self) -> str:
        return (
            f"{self.subject:<7} {self.catalog:<7} {self.section:<8} {self.component:<10} "
            f"{self.session:<6} {self.units:>5} {self.totenrl:>7} {self.capenrl:>7} {self.instructor}"
        )

    @classmethod
    def from_csv_row(cls, row: dict) -> "ScheduleItem":
        """Create a ScheduleItem from a DictReader row with safe casting."""
        def to_int(x: Optional[str]) -> int:
            x = (x or "").strip()
            return int(float(x)) if x else 0

        return cls(
            subject=(row.get("Subject") or "").strip(),
            catalog=(row.get("Catalog") or "").strip(),
            section=(row.get("Section") or "").strip(),
            component=(row.get("Component") or "").strip(),
            session=(row.get("Session") or "").strip(),
            units=to_int(row.get("Units")),
            totenrl=to_int(row.get("TotEnrl")),
            capenrl=to_int(row.get("CapEnrl")),
            instructor=(row.get("Instructor") or "").strip(),
        )


# ----------------------------- Schedule Store (dict/hash table) ----------------------------- #
class Schedule:
    """
    Stores ScheduleItem objects in a dict (hash table) keyed by Subject_Catalog_Section.

    Why a dict?
    Python dicts are hash tables: they compute a hash of the key and index into an internal array,
    giving O(1) average-time insert and lookup—ideal for fast course retrieval.
    """

    def __init__(self) -> None:
        self._items: Dict[str, ScheduleItem] = {}

    def __len__(self) -> int:
        return len(self._items)

    def items(self) -> Iterable[ScheduleItem]:
        return self._items.values()

    def add(self, item: ScheduleItem) -> None:
        self._items[item.key()] = item  # overwrite on duplicate key is fine for this dataset

    # ---------- Load from CSV ----------
    def load_csv(self, path: str) -> int:
        """
        Load schedule rows from a CSV file using csv.DictReader.
        Returns the number of successfully loaded rows.
        """
        count = 0
        with open(path, encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f)
            for row in reader:
                item = ScheduleItem.from_csv_row(row)
                # minimal validation: require subject+catalog+section
                if item.subject and item.catalog and item.section:
                    self.add(item)
                    count += 1
        return count

    # ---------- Printing helpers ----------
    @staticmethod
    def print_block(items: Iterable[ScheduleItem]) -> str:
        lines = [ScheduleItem.header()]
        lines += [it.pretty() for it in items]
        return "\n".join(lines)

    def print_all(self) -> str:
        return self.print_block(self.items())

    # ---------- Search / Filter (list comprehensions) ----------
    def find_by_subject(self, subject: str) -> List[ScheduleItem]:
        s = subject.strip().upper()
        return [it for it in self.items() if it.subject.upper() == s]

    def find_by_subject_catalog(self, subject: str, catalog: str) -> List[ScheduleItem]:
        s = subject.strip().upper()
        c = (catalog or "").strip().upper()
        return [it for it in self.items() if it.subject.upper() == s and it.catalog.upper() == c]

    def find_by_instructor_last_name(self, last_name: str) -> List[ScheduleItem]:
        """
        CSV keeps instructor as 'Last,First ...'.
        Match on exact last-name (case-insensitive).
        """
        q = last_name.strip().lower()
        return [
            it for it in self.items()
            if (it.instructor.split(",")[0].strip().lower() if it.instructor else "") == q
        ]


# ----------------------------- CLI ----------------------------- #
MENU = """
Course Schedule System
1) Display all
2) Search by subject (e.g., 'BIO')
3) Search by subject + catalog (e.g., 'BIO' + '142')
4) Search by instructor last name (e.g., 'Abrahams')
Q) Quit
> """.strip()


def run_menu(schedule: Schedule) -> None:
    while True:
        choice = input(MENU + " ").strip().lower()
        if choice == "1":
            print("\n" + schedule.print_all() + "\n")
        elif choice == "2":
            subj = input("Subject: ").strip()
            results = schedule.find_by_subject(subj)
            print(f"\nFound {len(results)} result(s) for subject='{subj}'.")
            if results:
                print(schedule.print_block(results))
            print()
        elif choice == "3":
            subj = input("Subject: ").strip()
            cat = input("Catalog: ").strip()
            results = schedule.find_by_subject_catalog(subj, cat)
            print(f"\nFound {len(results)} result(s) for {subj} {cat}.")
            if results:
                print(schedule.print_block(results))
            print()
        elif choice == "4":
            last = input("Instructor last name: ").strip()
            results = schedule.find_by_instructor_last_name(last)
            print(f"\nFound {len(results)} result(s) for last name='{last}'.")
            if results:
                print(schedule.print_block(results))
            print()
        elif choice in {"q", "quit"}:
            print("Goodbye!")
            return
        else:
            print("Invalid choice. Try again.\n")


def main() -> None:
    parser = argparse.ArgumentParser(description="Course Schedule System (single-file)")
    parser.add_argument(
        "--csv",
        default="courses.csv",
        help="Path to CSV file (default: courses.csv)",
    )
    args = parser.parse_args()

    sched = Schedule()
    loaded = sched.load_csv(args.csv)
    print(f"Loaded {loaded} course row(s) from: {args.csv}")
    run_menu(sched)


if __name__ == "__main__":
    main()
