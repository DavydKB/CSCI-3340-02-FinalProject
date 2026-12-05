from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import Club, Event


class EventPageTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username="eventtester",
            password="test-password",
        )
        self.client.force_login(self.user)

    def test_creates_event_and_redirects_to_event_page(self):
        response = self.client.post(
            reverse("event_page"),
            {
                "name": "Spring Festival",
                "description": "Campus lawn event",
                "start_time": "2027-04-10T14:30",
            },
        )

        self.assertRedirects(response, reverse("event_page"))
        self.assertTrue(Event.objects.filter(name="Spring Festival").exists())

    def test_search_filters_events_by_name_or_description(self):
        Event.objects.create(
            name="Coding Workshop",
            description="Learn Django",
            start_time=timezone.now(),
        )
        Event.objects.create(
            name="Career Fair",
            description="Meet local employers",
            start_time=timezone.now(),
        )

        response = self.client.get(
            reverse("event_page"),
            {"q": "Django", "status": "all"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Coding Workshop")
        self.assertNotContains(response, "Career Fair")


class ClubPageTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username="clubtester",
            password="test-password",
        )
        self.client.force_login(self.user)

    def test_creates_club_and_redirects_to_club_page(self):
        response = self.client.post(
            reverse("club_search"),
            {
                "name": "Chess Club",
                "description": "Weekly strategy games",
            },
        )

        self.assertRedirects(response, reverse("club_search"))
        self.assertTrue(Club.objects.filter(name="Chess Club").exists())
        club = Club.objects.get(name="Chess Club")
        self.assertIn(self.user, club.members.all())

    def test_search_filters_clubs_by_name_or_description(self):
        Club.objects.create(name="Coding Club", description="Build apps")
        Club.objects.create(name="Book Club", description="Read novels")

        response = self.client.get(
            reverse("club_search"),
            {"q": "apps"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Coding Club")
        self.assertNotContains(response, "Book Club")

    def test_other_users_clubs_are_listed_and_have_detail_links(self):
        creator = get_user_model().objects.create_user(
            username="clubcreator",
            password="test-password",
        )
        club = Club.objects.create(
            name="Photography Club",
            description="Take campus photos",
        )
        club.members.add(creator)

        response = self.client.get(reverse("club_search"))

        self.assertContains(response, "Photography Club")
        self.assertContains(response, reverse("club_detail", args=[club.id]))

    def test_user_can_view_and_join_another_clubs_details(self):
        club = Club.objects.create(
            name="Robotics Club",
            description="Build robots together",
        )

        detail_url = reverse("club_detail", args=[club.id])
        response = self.client.get(detail_url)

        self.assertContains(response, "Build robots together")
        self.assertContains(response, "Join club")
        self.assertNotIn(self.user, club.members.all())

        response = self.client.post(reverse("join_club", args=[club.id]))

        self.assertRedirects(response, detail_url)
        self.assertIn(self.user, club.members.all())
        self.assertContains(self.client.get(detail_url), "You are a member of this club.")
