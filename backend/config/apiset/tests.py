from django.contrib.auth.models import Group, User
from rest_framework.test import APITestCase


class AccountPermissionTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="member")
        self.admin = User.objects.create_user(username="admin", is_staff=True)
        self.group = Group.objects.create(name="members")

    def test_account_endpoints_require_staff(self):
        for user in (None, self.user):
            self.client.force_authenticate(user)
            for collection, pk in (("users", self.user.pk), ("groups", self.group.pk)):
                for method, url in (
                    ("get", f"/{collection}/"),
                    ("post", f"/{collection}/"),
                    ("get", f"/{collection}/{pk}/"),
                    ("put", f"/{collection}/{pk}/"),
                    ("patch", f"/{collection}/{pk}/"),
                    ("delete", f"/{collection}/{pk}/"),
                ):
                    with self.subTest(user=user, method=method, url=url):
                        self.assertIn(getattr(self.client, method)(url).status_code, (401, 403))

    def test_staff_can_list_accounts(self):
        self.client.force_authenticate(self.admin)
        for url in ("/users/", "/groups/"):
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 200)

    def test_staff_can_create_user_without_password_and_assign_groups(self):
        self.client.force_authenticate(self.admin)
        response = self.client.post(
            "/users/",
            {
                "username": "newmember",
                "email": "newmember@example.com",
                "groups": [f"http://testserver/groups/{self.group.pk}/"],
            },
            format="json",
        )
        self.assertEqual(response.status_code, 201)
        self.assertNotIn("password", response.data)
        user = User.objects.get(username="newmember")
        self.assertEqual(user.email, "newmember@example.com")
        self.assertEqual(list(user.groups.all()), [self.group])

    def test_user_creation_rejects_missing_or_duplicate_username(self):
        self.client.force_authenticate(self.admin)
        initial_count = User.objects.count()
        for payload in ({}, {"username": ""}, {"username": self.user.username}):
            with self.subTest(payload=payload):
                response = self.client.post("/users/", payload, format="json")
                self.assertEqual(response.status_code, 400)
                self.assertIn("username", response.data)
        self.assertEqual(User.objects.count(), initial_count)

    def test_staff_can_update_user_without_changing_password(self):
        self.client.force_authenticate(self.admin)
        self.user.set_password("River!Cloud72-Sunrise")
        self.user.save(update_fields=["password"])
        original_password = self.user.password
        response = self.client.patch(
            f"/users/{self.user.pk}/",
            {
                "email": "member@example.com",
                "groups": [f"http://testserver/groups/{self.group.pk}/"],
            },
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertNotIn("password", response.data)
        self.user.refresh_from_db()
        self.assertEqual(self.user.email, "member@example.com")
        self.assertEqual(list(self.user.groups.all()), [self.group])
        self.assertEqual(self.user.password, original_password)


class SignupAndProfileTests(APITestCase):
    def test_signup_login_update_and_logout(self):
        password = "Sunrise!Cloud72-River"
        signup = {
            "accountId": "test_member",
            "name": "Example Member", "password": password,
        }
        availability_url = "/api/users/account-id-availability/?accountId=test_member"
        self.assertTrue(self.client.get(availability_url).data["available"])
        response = self.client.post("/api/users/", signup, format="json")
        self.assertEqual(response.status_code, 201)
        self.assertEqual(set(response.data), {"id", "accountId", "name", "email"})
        self.assertEqual(User.objects.get(pk=response.data["id"]).username, "test_member")
        self.assertEqual(response.data["email"], "")
        self.assertFalse(self.client.get(availability_url).data["available"])
        response = self.client.post("/api/users/", signup, format="json")
        self.assertEqual(response.status_code, 409)
        self.assertEqual(response.data["code"], "ACCOUNT_ID_ALREADY_REGISTERED")

        response = self.client.post(
            "/api/login/", {"username": signup["accountId"], "password": password}, format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.client.get("/api/me/").status_code, 401)
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {response.data['token']}")
        response = self.client.put(
            "/api/me/", {"name": "Updated Member", "email": None, "password": None}, format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["name"], "Updated Member")
        self.assertEqual(response.data["email"], "")
        self.assertEqual(response.data["accountId"], "test_member")
        self.assertEqual(self.client.post("/api/logout/").status_code, 204)
        self.assertEqual(self.client.get("/api/me/").status_code, 401)

    def test_existing_account_can_log_in_with_its_account_id(self):
        from config.apiset.models import AccountProfile

        password = "Sunrise!Cloud72-River"
        user = User.objects.create_user(
            username="legacy@example.com", email="legacy@example.com", password=password,
        )
        AccountProfile.objects.create(user=user, account_id="legacy_member")
        response = self.client.post(
            "/api/login/", {"username": "legacy_member", "password": password}, format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {response.data['token']}")
        response = self.client.get("/api/me/")
        self.assertEqual(response.data["id"], user.pk)

    def test_password_change_revokes_existing_token(self):
        from rest_framework.authtoken.models import Token

        user = User.objects.create_user(username="member", password="Sunrise!Cloud72-River")
        token = Token.objects.create(user=user)
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {token.key}")
        response = self.client.patch(
            "/api/me/", {"password": "Valley!Snow64-Blossom"}, format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.client.get("/api/me/").status_code, 401)
        user.refresh_from_db()
        self.assertTrue(user.check_password("Valley!Snow64-Blossom"))
