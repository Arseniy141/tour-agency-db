import unittest
from database.queries import (
    hash_password,
    verify_password,
    authenticate_user,
    get_operators_sales_report,
)


class TestTourAgencyApp(unittest.TestCase):
    def test_password_hashing(self):
        """Проверка генерации и валидации хэша PBKDF2-HMAC-SHA256."""
        pwd_hash = hash_password("TestPass123")
        self.assertIn("$", pwd_hash)
        self.assertTrue(verify_password("TestPass123", pwd_hash))
        self.assertFalse(verify_password("WrongPass", pwd_hash))

    def test_authenticate_valid_admin(self):
        """TU01: Успешная аутентификация администратора."""
        result = authenticate_user("admin", "admin")
        self.assertIsNotNone(result)
        login, role = result
        self.assertEqual(login, "admin")
        self.assertEqual(role, "Администратор")

    def test_authenticate_invalid_password(self):
        """TU02: Отказ в доступе при неверном пароле."""
        result = authenticate_user("admin", "wrong_password")
        self.assertIsNone(result)

    def test_operators_sales_report(self):
        """TU11: Формирование отчёта по туроператорам."""
        cols, rows = get_operators_sales_report("2026-01-01", "2026-12-31")
        self.assertIn("operator_name", cols)
        self.assertIn("total_sales_sum", cols)
        self.assertIsInstance(rows, list)


if __name__ == "__main__":
    unittest.main()