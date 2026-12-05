from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import Club, Event, Post, Profile


class EventPageTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username="eventtester",
            password="test-password",
        )
        self.client.force_login(self.user)

    def test_creates_event_and_redirects_to_event_page(self):
        start_time = timezone.localtime(timezone.now() + timedelta(days=1))
        end_time = start_time + timedelta(hours=2)
        response = self.client.post(
            reverse("event_page"),
            {
                "name": "Spring Festival",
                "description": "Campus lawn event",
                "start_time": start_time.strftime("%Y-%m-%dT%H:%M"),
                "end_time": end_time.strftime("%Y-%m-%dT%H:%M"),
            },
        )

        self.assertRedirects(response, reverse("event_page"))
        event = Event.objects.get(name="Spring Festival")
        self.assertEqual(event.created_by, self.user)
        self.assertIn(self.user, event.participants.all())

    def test_event_end_time_must_follow_start_time(self):
        start_time = timezone.localtime(timezone.now() + timedelta(days=1))
        end_time = start_time - timedelta(hours=1)

        response = self.client.post(
            reverse("event_page"),
            {
                "name": "Invalid Event",
                "start_time": start_time.strftime("%Y-%m-%dT%H:%M"),
                "end_time": end_time.strftime("%Y-%m-%dT%H:%M"),
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "The end time must be after the start time.")
        self.assertFalse(Event.objects.filter(name="Invalid Event").exists())

    def test_search_filters_events_by_name_or_description(self):
        start_time = timezone.now() + timedelta(hours=1)
        end_time = start_time + timedelta(hours=2)
        Event.objects.create(
            name="Coding Workshop",
            description="Learn Django",
            start_time=start_time,
            end_time=end_time,
        )
        Event.objects.create(
            name="Career Fair",
            description="Meet local employers",
            start_time=start_time,
            end_time=end_time,
        )

        response = self.client.get(
            reverse("event_page"),
            {"q": "Django", "status": "all"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Coding Workshop")
        self.assertNotContains(response, "Career Fair")

    def test_user_can_view_join_and_leave_an_active_event(self):
        start_time = timezone.now() + timedelta(hours=1)
        event = Event.objects.create(
            name="Film Night",
            description="Outdoor screening",
            start_time=start_time,
            end_time=start_time + timedelta(hours=2),
        )
        detail_url = reverse("event_detail", args=[event.id])

        response = self.client.get(detail_url)
        self.assertContains(response, "Outdoor screening")
        self.assertContains(response, "Join event")
        self.assertNotIn(self.user, event.participants.all())

        response = self.client.post(reverse("join_event", args=[event.id]))
        self.assertRedirects(response, detail_url)
        self.assertIn(self.user, event.participants.all())

        response = self.client.post(reverse("leave_event", args=[event.id]))
        self.assertRedirects(response, detail_url)
        self.assertNotIn(self.user, event.participants.all())

    def test_only_event_creator_can_delete_and_expired_events_are_removed(self):
        start_time = timezone.now() + timedelta(hours=1)
        event = Event.objects.create(
            name="Owned Event",
            start_time=start_time,
            end_time=start_time + timedelta(hours=1),
            created_by=self.user,
        )
        other_user = get_user_model().objects.create_user(
            username="eventother",
            password="test-password",
        )
        self.client.force_login(other_user)
        response = self.client.post(reverse("delete_event", args=[event.id]))
        self.assertEqual(response.status_code, 404)
        self.assertTrue(Event.objects.filter(id=event.id).exists())

        expired_event = Event.objects.create(
            name="Expired Event",
            start_time=timezone.now() - timedelta(hours=2),
            end_time=timezone.now() - timedelta(hours=1),
        )
        response = self.client.get(reverse("event_page"))
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Event.objects.filter(id=expired_event.id).exists())
        self.assertContains(response, "Owned Event")

    def test_creator_can_delete_their_event(self):
        start_time = timezone.now() + timedelta(hours=1)
        event = Event.objects.create(
            name="Creator Event",
            start_time=start_time,
            end_time=start_time + timedelta(hours=1),
            created_by=self.user,
        )
        response = self.client.post(reverse("delete_event", args=[event.id]))
        self.assertRedirects(response, reverse("event_page"))
        self.assertFalse(Event.objects.filter(id=event.id).exists())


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
        self.assertEqual(club.created_by, self.user)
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

    def test_member_can_leave_club_and_owner_can_remove_another_member(self):
        club = Club.objects.create(
            name="Garden Club",
            created_by=self.user,
        )
        other_user = get_user_model().objects.create_user(
            username="clubmember",
            password="test-password",
        )
        club.members.add(self.user, other_user)

        response = self.client.post(reverse("leave_club", args=[club.id]))
        self.assertRedirects(response, reverse("club_detail", args=[club.id]))
        self.assertNotIn(self.user, club.members.all())

        response = self.client.post(
            reverse("remove_club_member", args=[club.id, other_user.id])
        )
        self.assertRedirects(response, reverse("club_detail", args=[club.id]))
        self.assertNotIn(other_user, club.members.all())

    def test_non_owner_cannot_remove_club_members(self):
        owner = get_user_model().objects.create_user(
            username="clubowner",
            password="test-password",
        )
        member = get_user_model().objects.create_user(
            username="clubmember2",
            password="test-password",
        )
        club = Club.objects.create(name="Music Club", created_by=owner)
        club.members.add(owner, member)

        response = self.client.post(
            reverse("remove_club_member", args=[club.id, member.id])
        )

        self.assertEqual(response.status_code, 404)
        self.assertIn(member, club.members.all())


class GlobalSearchTests(TestCase):
    def setUp(self):
        user_model = get_user_model()
        self.viewer = user_model.objects.create_user(
            username="searchviewer",
            password="test-password",
        )
        self.result_user = user_model.objects.create_user(
            username="campus_student",
            password="test-password",
        )
        Profile.objects.create(
            user=self.result_user,
            name="Campus Eagle",
            bio="Interested in campus science",
        )
        self.post = Post.objects.create(
            author=self.result_user,
            title="Campus Festival",
            body="A guide to the spring festival",
        )
        self.club = Club.objects.create(
            name="Campus Chess Club",
            description="Play chess with classmates",
        )
        start_time = timezone.now() + timedelta(days=1)
        self.event = Event.objects.create(
            name="Campus Mixer",
            description="Meet other students",
            start_time=start_time,
            end_time=start_time + timedelta(hours=2),
        )
        self.client.force_login(self.viewer)

    def test_all_search_returns_posts_people_clubs_and_active_events(self):
        response = self.client.get(reverse("search"), {"q": "campus"})

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.post.title)
        self.assertContains(response, "Campus Eagle")
        self.assertContains(response, self.club.name)
        self.assertContains(response, self.event.name)
        self.assertContains(response, reverse("post_detail", args=[self.post.id]))
        self.assertContains(response, reverse("user_detail", args=[self.result_user.id]))
        self.assertContains(response, reverse("club_detail", args=[self.club.id]))
        self.assertContains(response, reverse("event_detail", args=[self.event.id]))

    def test_search_tabs_filter_results_and_user_profiles_are_searchable(self):
        response = self.client.get(
            reverse("search"),
            {"q": "campus", "type": "posts"},
        )
        self.assertContains(response, self.post.title)
        self.assertNotContains(response, self.club.name)

        response = self.client.get(
            reverse("search"),
            {"q": "Eagle", "type": "users"},
        )
        self.assertContains(response, "Campus Eagle")
        self.assertContains(response, "@campus_student")
        self.assertNotContains(response, self.post.title)

    def test_user_search_result_links_to_public_profile(self):
        response = self.client.get(
            reverse("user_detail", args=[self.result_user.id])
        )

        self.assertContains(response, "Campus Eagle")
        self.assertContains(response, self.post.title)
