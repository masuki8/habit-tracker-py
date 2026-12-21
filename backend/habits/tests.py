from django.contrib.auth.models import User
from rest_framework.test import APITestCase

from habits.models import Habit


class HabitPermissionTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="owner")
        self.other = User.objects.create_user(username="other")
        self.habit = Habit.objects.create(
            user=self.user, title="Reading", description="", icon="book"
        )
        self.other_habit = Habit.objects.create(
            user=self.other, title="Walking", description="", icon="book"
        )
        self.detail_url = f"/api/me/habits/{self.habit.pk}/"

    def test_anonymous_access_is_denied(self):
        for method, url in [
            ("get", "/api/me/habits/"),
            ("post", "/api/me/habits/"),
            ("get", self.detail_url),
            ("put", self.detail_url),
            ("patch", self.detail_url),
            ("delete", self.detail_url),
        ]:
            with self.subTest(method=method, url=url):
                response = getattr(self.client, method)(url)
                self.assertIn(response.status_code, (401, 403))

    def test_list_contains_only_own_habits(self):
        self.client.force_authenticate(self.user)
        response = self.client.get("/api/me/habits/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"][0]["id"], self.habit.pk)

    def test_create_without_description_uses_empty_string(self):
        self.client.force_authenticate(self.user)
        response = self.client.post(
            "/api/me/habits/", {"title": "Reading", "icon": "book"}, format="json"
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(Habit.objects.get(pk=response.data["id"]).description, "")

    def test_create_requires_nonempty_icon(self):
        self.client.force_authenticate(self.user)
        for payload in ({"title": "Reading"}, {"title": "Reading", "icon": ""}):
            with self.subTest(payload=payload):
                response = self.client.post("/api/me/habits/", payload, format="json")
                self.assertEqual(response.status_code, 400)
                self.assertIn("icon", response.data)

    def test_get_queryset_is_not_an_endpoint(self):
        self.client.force_authenticate(self.user)
        response = self.client.get(self.detail_url + "get_queryset/")
        self.assertEqual(response.status_code, 404)

    def test_other_users_cannot_access_detail(self):
        self.client.force_authenticate(self.other)
        for method in ("get", "put", "patch", "delete"):
            with self.subTest(method=method):
                response = getattr(self.client, method)(self.detail_url)
                self.assertEqual(response.status_code, 404)
        self.habit.refresh_from_db()
        self.assertEqual(self.habit.title, "Reading")

    def test_create_assigns_logged_in_user_despite_supplied_owner(self):
        self.client.force_authenticate(self.user)
        response = self.client.post(
            "/api/me/habits/",
            {"title": "Exercise", "description": "", "icon": "book", "user": self.other.pk},
            format="json",
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(Habit.objects.get(pk=response.data["id"]).user_id, self.user.pk)

    def test_owner_can_read_update_and_delete_without_transferring_ownership(self):
        self.client.force_authenticate(self.user)
        self.assertEqual(self.client.get(self.detail_url).status_code, 200)
        for method in ("put", "patch"):
            with self.subTest(method=method):
                response = getattr(self.client, method)(
                    self.detail_url,
                    {"title": "New title", "description": "", "icon": "book", "user": self.other.pk},
                    format="json",
                )
                self.assertEqual(response.status_code, 200)
                self.habit.refresh_from_db()
                self.assertEqual(self.habit.title, "New title")
                self.assertEqual(self.habit.user_id, self.user.pk)
        self.assertEqual(self.client.delete(self.detail_url).status_code, 204)
        self.assertFalse(Habit.objects.filter(pk=self.habit.pk).exists())


class HeatMapRecordTests(APITestCase):
    def setUp(self):
        from datetime import timedelta
        from django.utils import timezone
        from habits.models import Record

        self.user = User.objects.create_user(username="heatmap-owner")
        self.other = User.objects.create_user(username="heatmap-other")
        self.habit = Habit.objects.create(user=self.user, title="Read", icon="book")
        self.other_habit = Habit.objects.create(user=self.other, title="Walk", icon="walk")
        self.today = timezone.localdate()
        for days in (0, 13, 14, -1):
            Record.objects.create(habit=self.habit, content="private note",
                                  recorded=self.today - timedelta(days=days), level=3)
        Record.objects.create(habit=self.other_habit, content="other note",
                              recorded=self.today, level=5)
        self.client.force_authenticate(self.user)

    def test_list_and_detail_include_only_two_weeks_of_heatmap_fields(self):
        from datetime import timedelta
        expected = [
            {"recorded": (self.today - timedelta(days=13)).isoformat(), "level": 3},
            {"recorded": self.today.isoformat(), "level": 3},
        ]
        response = self.client.get("/api/me/habits/", {"days": 14})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"][0]["records"], expected)
        response = self.client.get(f"/api/me/habits/{self.habit.pk}/", {"days": 14})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["records"], expected)

    def test_empty_records_and_constant_query_count(self):
        with self.assertNumQueries(3):
            self.client.get("/api/me/habits/", {"days": 14})
        empty = Habit.objects.create(user=self.user, title="Empty", icon="book")
        with self.assertNumQueries(3):
            response = self.client.get("/api/me/habits/", {"days": 14})
        result = next(h for h in response.data["results"] if h["id"] == empty.pk)
        self.assertEqual(result["records"], [])

    def test_records_are_grouped_by_date_using_maximum_level(self):
        from habits.models import Record

        for level in (5, 1):
            Record.objects.create(
                habit=self.habit, content="Another entry",
                recorded=self.today, level=level,
            )
        for url in ("/api/me/habits/", f"/api/me/habits/{self.habit.pk}/"):
            with self.subTest(url=url):
                response = self.client.get(url, {"days": 14})
                self.assertEqual(response.status_code, 200)
                habit = response.data["results"][0] if url == "/api/me/habits/" else response.data
                self.assertEqual(len(habit["records"]), 2)
                self.assertEqual(habit["records"][-1], {
                    "recorded": self.today.isoformat(), "level": 5,
                })

    def test_serializer_uses_prefetched_records_without_database_queries(self):
        from types import SimpleNamespace
        from habits.serializers import HabitReadSerializer
        from habits.views import HabitViewSet

        view = HabitViewSet()
        view.request = SimpleNamespace(user=self.user, query_params={"days": "14"})
        view.action = "retrieve"
        habit = view.get_queryset().get(pk=self.habit.pk)
        with self.assertNumQueries(0):
            data = HabitReadSerializer(habit).data
        self.assertEqual(len(data["records"]), 2)

    def test_create_record_and_reject_other_owners_habit(self):
        payload = {"habit": self.habit.pk, "content": "Read", "recorded": str(self.today)}
        response = self.client.post("/api/me/records/", payload, format="json")
        self.assertEqual(response.status_code, 201)
        record_id = response.data["id"]
        response = self.client.patch(f"/api/me/records/{record_id}/", {"level": 4}, format="json")
        self.assertEqual(response.status_code, 200)
        payload["habit"] = self.other_habit.pk
        self.assertEqual(self.client.post("/api/me/records/", payload, format="json").status_code, 400)
        self.assertEqual(self.client.patch(f"/api/me/records/{record_id}/",
                         {"habit": self.other_habit.pk}, format="json").status_code, 400)
        self.client.force_authenticate(self.other)
        for method in ("get", "patch", "delete"):
            self.assertEqual(getattr(self.client, method)(f"/api/me/records/{record_id}/").status_code, 404)

    def test_record_filter_and_level_validation(self):
        response = self.client.get("/api/me/records/", {"habit_id": self.other_habit.pk})
        self.assertEqual(response.data["count"], 0)
        self.assertEqual(self.client.get("/api/me/records/?habit_id=bad").status_code, 400)
        for level in (0, 6):
            response = self.client.post("/api/me/records/", {"habit": self.habit.pk,
                "content": "Read", "recorded": str(self.today), "level": level}, format="json")
            self.assertEqual(response.status_code, 400)


    def test_default_and_zero_return_habit_without_records_or_record_query(self):
        for params in ({}, {"days": 0}):
            for url, query_count in (("/api/me/habits/", 2), (f"/api/me/habits/{self.habit.pk}/", 1)):
                with self.subTest(params=params, url=url):
                    with self.assertNumQueries(query_count):
                        response = self.client.get(url, params)
                    self.assertEqual(response.status_code, 200)
                    habit = response.data["results"][0] if url == "/api/me/habits/" else response.data
                    self.assertNotIn("records", habit)

    def test_days_validation_and_single_day(self):
        for url in ("/api/me/habits/", f"/api/me/habits/{self.habit.pk}/"):
            for days in ("bad", "", "1.5", "-1", "366"):
                with self.subTest(url=url, days=days):
                    response = self.client.get(url, {"days": days})
                    self.assertEqual(response.status_code, 400)
                    self.assertIn("days", response.data)
            response = self.client.get(url, {"days": 1})
            self.assertEqual(response.status_code, 200)
            habit = response.data["results"][0] if url == "/api/me/habits/" else response.data
            self.assertEqual(habit["records"], [{"recorded": self.today.isoformat(), "level": 3}])


class HabitRelatedResourceTests(APITestCase):
    def setUp(self):
        from django.utils import timezone
        from habits.models import Record, Template

        self.user = User.objects.create_user(username="related-owner")
        self.other = User.objects.create_user(username="related-other")
        self.habit = Habit.objects.create(user=self.user, title="Read", icon="book")
        self.other_habit = Habit.objects.create(user=self.other, title="Walk", icon="walk")
        self.another_habit = Habit.objects.create(user=self.user, title="Run", icon="run")
        self.resources = {}
        for name, model in (("records", Record), ("templates", Template)):
            extra = {"recorded": timezone.localdate()} if name == "records" else {}
            own = model.objects.create(habit=self.habit, content="Own", **extra)
            other = model.objects.create(habit=self.other_habit, content="Other", **extra)
            model.objects.create(habit=self.another_habit, content="Another", **extra)
            self.resources[name] = (own, other, extra)
        self.client.force_authenticate(self.user)

    def test_filter_accepts_own_habit_and_does_not_expose_other_habits(self):
        for name, (own, _, _) in self.resources.items():
            with self.subTest(resource=name):
                response = self.client.get(f"/api/me/{name}/", {"habit_id": self.habit.pk})
                self.assertEqual(response.status_code, 200)
                self.assertEqual([item["id"] for item in response.data["results"]], [own.pk])
                response = self.client.get(f"/api/me/{name}/", {"habit_id": self.other_habit.pk})
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.data["count"], 0)
                for value in ("invalid", "", "0", "-1", "1.5", str(2**63)):
                    self.assertEqual(self.client.get(f"/api/me/{name}/", {"habit_id": value}).status_code, 400)

    def test_resources_require_authentication(self):
        self.client.force_authenticate(None)
        for name in self.resources:
            self.assertIn(self.client.get(f"/api/me/{name}/").status_code, (401, 403))

    def test_write_references_are_limited_to_owned_habits(self):
        for name, (own, other, extra) in self.resources.items():
            with self.subTest(resource=name):
                payload = {"habit": self.other_habit.pk, "content": "New", **extra}
                self.assertEqual(self.client.post(f"/api/me/{name}/", payload, format="json").status_code, 400)
                self.assertEqual(self.client.patch(f"/api/me/{name}/{own.pk}/",
                    {"habit": self.other_habit.pk}, format="json").status_code, 400)
                payload["habit"] = self.habit.pk
                self.assertEqual(self.client.post(f"/api/me/{name}/", payload, format="json").status_code, 201)
                for method in ("get", "patch", "delete"):
                    self.assertEqual(getattr(self.client, method)(f"/api/me/{name}/{other.pk}/").status_code, 404)


class MonthlyRecordTests(APITestCase):
    def test_monthly_records_are_scoped_and_grouped_by_date(self):
        from habits.models import Record

        user = User.objects.create_user(username="month-owner")
        other = User.objects.create_user(username="month-other")
        habit = Habit.objects.create(user=user, title="Read", icon="book")
        other_habit = Habit.objects.create(user=other, title="Walk", icon="walk")
        for recorded, level in (("2026-12-01", 2), ("2026-12-01", 5), ("2027-01-01", 4)):
            Record.objects.create(habit=habit, content="Note", recorded=recorded, level=level)

        self.client.force_authenticate(user)
        url = f"/api/me/habits/{habit.pk}/month/"
        response = self.client.get(url + "2026-12/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data, {
            "month": "2026-12", "records": [{"recorded": "2026-12-01", "level": 5}],
        })
        self.assertEqual(self.client.get(url + "2026-11/").data["records"], [])
        self.assertEqual(self.client.get(url + "2026-13/").status_code, 400)
        self.assertEqual(
            self.client.get(f"/api/me/habits/{other_habit.pk}/month/2026-12/").status_code, 404,
        )
