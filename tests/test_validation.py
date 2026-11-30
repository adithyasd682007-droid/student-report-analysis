import unittest

import pandas as pd

from utils.validation import (
    DatasetValidationError,
    REQUIRED_COLUMNS,
    read_csv_bytes,
    validate_dataframe,
)


def valid_frame(rows=2):
    return pd.DataFrame(
        [{column: (f"S{index}" if column == "Student_ID" else f"Student {index}" if column == "Name" else 80) for column in REQUIRED_COLUMNS} for index in range(rows)]
    )


class ValidationTests(unittest.TestCase):
    def test_valid_rows_are_kept(self):
        result = validate_dataframe(valid_frame())
        self.assertEqual(len(result.data), 2)
        self.assertEqual(result.rejected_rows, 0)
        self.assertEqual(result.issues, [])

    def test_csv_upload_bytes_are_parsed_and_validated(self):
        uploaded = valid_frame().to_csv(index=False).encode("utf-8")
        result = validate_dataframe(read_csv_bytes(uploaded))
        self.assertEqual(len(result.data), 2)

    def test_missing_columns_fail_clearly(self):
        with self.assertRaisesRegex(DatasetValidationError, "Missing required columns"):
            validate_dataframe(pd.DataFrame({"Student_ID": ["S1"]}))

    def test_duplicate_ids_exclude_all_matching_rows(self):
        frame = valid_frame(3)
        frame.loc[1, "Student_ID"] = frame.loc[0, "Student_ID"]
        result = validate_dataframe(frame)
        self.assertEqual(len(result.data), 1)
        self.assertEqual(result.duplicate_ids, 2)
        self.assertTrue(result.issues)

    def test_invalid_ranges_and_missing_numeric_values_are_excluded(self):
        frame = valid_frame(4)
        frame["Physics"] = frame["Physics"].astype(object)
        frame.loc[0, "Math"] = 101
        frame.loc[1, "Physics"] = "not a mark"
        frame.loc[2, "Attendance_Percentage"] = None
        result = validate_dataframe(frame)
        self.assertEqual(len(result.data), 1)
        self.assertEqual(result.rejected_rows, 3)

    def test_empty_after_validation_fails_safely(self):
        frame = valid_frame(1)
        frame.loc[0, "Math"] = -1
        with self.assertRaisesRegex(DatasetValidationError, "No valid student rows remain"):
            validate_dataframe(frame)

    def test_bad_csv_encoding_or_format_has_readable_error(self):
        with self.assertRaises(DatasetValidationError):
            read_csv_bytes(b"\xff\xfe\x00")


if __name__ == "__main__":
    unittest.main()
