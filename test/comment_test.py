from datetime import timedelta

import comments
import utils
from praw_wrapper import reddit_test, IngestDatabase, IngestComment
import static
from classes.reminder import Reminder


def test_process_comments_ingest(database, reddit):
	ingest_database = IngestDatabase(debug=True)
	ingest_database.set_default_client("updateme")

	created = utils.datetime_now()
	username = "Watchful1"
	comment_id = reddit_test.random_id()
	thread_id = reddit_test.random_id()
	comment = reddit_test.RedditObject(
		body=f"{static.TRIGGER}! 1 day",
		author=username,
		created=created,
		id=comment_id,
		link_id="t3_"+thread_id,
		permalink=f"/r/test/{thread_id}/_/{comment_id}/",
		subreddit="test"
	)

	reddit.add_comment(comment)

	ingest_database.add_comment(
		IngestComment(
			id=comment.id,
			author=comment.author.name,
			subreddit=comment.subreddit.display_name,
			created_utc=comment.created_utc,
			permalink=comment.permalink,
			link_id=comment.link_id,
			body=comment.body,
			client_id=ingest_database.default_client_id,
		)
	)

	comments.process_comments(reddit, database, ingest_database)
	result = comment.get_first_child().body

	assert "CLICK THIS LINK" in result

	reminders = database.get_all_user_reminders(username)
	assert len(reminders) == 1
	assert reminders[0].user.name == username
	assert reminders[0].message is None
	assert reminders[0].source == utils.reddit_link(comment.permalink)
	assert reminders[0].requested_date == created
	assert reminders[0].target_date == created + timedelta(hours=24)
	assert reminders[0].id is not None
	assert reminders[0].recurrence is None

	assert ingest_database.get_count_comments(None) == 0


def test_process_comments_skips_pure_mention(database, reddit):
	ingest_database = IngestDatabase(debug=True)
	ingest_database.set_default_client("updateme")

	created = utils.datetime_now()
	username = "Watchful1"
	comment_id = reddit_test.random_id()
	thread_id = reddit_test.random_id()
	comment = reddit_test.RedditObject(
		body=f"u/{static.ACCOUNT_NAME} 1 day",
		author=username,
		created=created,
		id=comment_id,
		link_id="t3_"+thread_id,
		permalink=f"/r/test/{thread_id}/_/{comment_id}/",
		subreddit="test"
	)

	reddit.add_comment(comment)

	ingest_database.add_comment(
		IngestComment(
			id=comment.id,
			author=comment.author.name,
			subreddit=comment.subreddit.display_name,
			created_utc=comment.created_utc,
			permalink=comment.permalink,
			link_id=comment.link_id,
			body=comment.body,
			client_id=ingest_database.default_client_id,
		)
	)

	comments.process_comments(reddit, database, ingest_database)

	# ingest entry should be marked-read (deleted) so it doesn't reappear
	assert ingest_database.get_count_comments(None) == 0
	# no reminder created via ingest — the inbox dispatch is supposed to own this
	assert len(database.get_all_user_reminders(username)) == 0
	# no reply posted on the comment
	assert len(comment.children) == 0


def test_process_comment(database, reddit):
	created = utils.datetime_now()
	username = "Watchful1"
	comment_id = reddit_test.random_id()
	thread_id = reddit_test.random_id()
	comment = reddit_test.RedditObject(
		body=f"{static.TRIGGER}! 1 day",
		author=username,
		created=created,
		id=comment_id,
		link_id="t3_"+thread_id,
		permalink=f"/r/test/{thread_id}/_/{comment_id}/",
		subreddit="test"
	)

	reddit.add_comment(comment)

	comments.process_comment(comment.get_ingest_comment(), reddit, database)
	result = comment.get_first_child().body

	assert "CLICK THIS LINK" in result

	reminders = database.get_all_user_reminders(username)
	assert len(reminders) == 1
	assert reminders[0].user.name == username
	assert reminders[0].message is None
	assert reminders[0].source == utils.reddit_link(comment.permalink)
	assert reminders[0].requested_date == created
	assert reminders[0].target_date == created + timedelta(hours=24)
	assert reminders[0].id is not None
	assert reminders[0].recurrence is None


def test_process_comment_no_space_after_trigger(database, reddit):
	created = utils.datetime_now()
	username = "Watchful1"
	comment_id = reddit_test.random_id()
	thread_id = reddit_test.random_id()
	comment = reddit_test.RedditObject(
		body=f"!{static.TRIGGER}210days",
		author=username,
		created=created,
		id=comment_id,
		link_id="t3_"+thread_id,
		permalink=f"/r/test/{thread_id}/_/{comment_id}/",
		subreddit="test"
	)

	reddit.add_comment(comment)

	comments.process_comment(comment.get_ingest_comment(), reddit, database)

	reminders = database.get_all_user_reminders(username)
	assert len(reminders) == 1
	assert reminders[0].target_date == created + timedelta(days=210)


def test_process_comment_split(database, reddit):
	created = utils.datetime_now()
	username = "Watchful1"
	comment_id = reddit_test.random_id()
	thread_id = reddit_test.random_id()
	comment = reddit_test.RedditObject(
		body=f"{static.TRIGGER_SPLIT}! 1 day",
		author=username,
		created=created,
		id=comment_id,
		link_id="t3_"+thread_id,
		permalink=f"/r/test/{thread_id}/_/{comment_id}/",
		subreddit="test"
	)

	reddit.add_comment(comment)

	comments.process_comment(comment.get_ingest_comment(), reddit, database)
	result = comment.get_first_child().body

	assert "CLICK THIS LINK" in result

	reminders = database.get_all_user_reminders(username)
	assert len(reminders) == 1
	assert reminders[0].user.name == username
	assert reminders[0].message is None
	assert reminders[0].source == utils.reddit_link(comment.permalink)
	assert reminders[0].requested_date == created
	assert reminders[0].target_date == created + timedelta(hours=24)
	assert reminders[0].id is not None
	assert reminders[0].recurrence is None


def test_process_comment_split_no_date(database, reddit):
	created = utils.datetime_now()
	username = "Watchful1"
	comment_id = reddit_test.random_id()
	thread_id = reddit_test.random_id()
	comment = reddit_test.RedditObject(
		body=f"{static.TRIGGER_SPLIT}! test",
		author=username,
		created=created,
		id=comment_id,
		link_id="t3_"+thread_id,
		permalink=f"/r/test/{thread_id}/_/{comment_id}/",
		subreddit="test"
	)

	reddit.add_comment(comment)

	comments.process_comment(comment.get_ingest_comment(), reddit, database)
	assert len(comment.children) == 0

	reminders = database.get_all_user_reminders(username)
	assert len(reminders) == 0


def test_process_comment_split_not_start(database, reddit):
	created = utils.datetime_now()
	username = "Watchful1"
	comment_id = reddit_test.random_id()
	thread_id = reddit_test.random_id()
	comment = reddit_test.RedditObject(
		body=f"this is a test {static.TRIGGER_SPLIT}! 1 day",
		author=username,
		created=created,
		id=comment_id,
		link_id="t3_"+thread_id,
		permalink=f"/r/test/{thread_id}/_/{comment_id}/",
		subreddit="test"
	)

	reddit.add_comment(comment)

	comments.process_comment(comment.get_ingest_comment(), reddit, database)
	assert len(comment.children) == 0

	reminders = database.get_all_user_reminders(username)
	assert len(reminders) == 0


def test_process_comment_timezone(database, reddit):
	user = database.get_or_add_user(user_name="Watchful1")
	user.timezone = "America/Los_Angeles"

	username = "Watchful1"
	comment_id = reddit_test.random_id()
	thread_id = reddit_test.random_id()
	created = utils.datetime_now()
	comment = reddit_test.RedditObject(
		body=f"{static.TRIGGER}! 1 day",
		author=username,
		created=created,
		id=comment_id,
		link_id="t3_"+thread_id,
		permalink=f"/r/test/{thread_id}/_/{comment_id}/",
		subreddit="test"
	)
	reddit.add_comment(comment)

	comments.process_comment(comment.get_ingest_comment(), reddit, database)
	result = comment.get_first_child().body

	assert "default time zone" in result
	assert "`America/Los_Angeles`" in result

	reminders = database.get_all_user_reminders(username)
	assert reminders[0].target_date == created + timedelta(hours=24)


def test_comment_in_thread(database, reddit):
	comment_id = reddit_test.random_id()
	thread_id = reddit_test.random_id()
	comment = reddit_test.RedditObject(
		body=f"{static.TRIGGER}! 1 day",
		author="Watchful1",
		created=utils.datetime_now(),
		id=comment_id,
		link_id="t3_"+thread_id,
		permalink=f"/r/test/{thread_id}/_/{comment_id}/",
		subreddit="test"
	)
	reddit.add_comment(comment)

	comments.process_comment(comment.get_ingest_comment(), reddit, database)

	comment_id_2 = reddit_test.random_id()
	comment_2 = reddit_test.RedditObject(
		body=f"{static.TRIGGER}! 1 day",
		author="Watchful1",
		created=utils.datetime_now(),
		id=comment_id_2,
		link_id="t3_"+thread_id,
		permalink=f"/r/test/{thread_id}/_/{comment_id_2}/",
		subreddit="test"
	)
	reddit.add_comment(comment_2)

	comments.process_comment(comment_2.get_ingest_comment(), reddit, database)

	assert len(comment_2.children) == 0
	assert len(reddit.sent_messages) == 1
	assert reddit.sent_messages[0].author.name == static.ACCOUNT_NAME
	assert "I've already replied to another comment in this thread" in reddit.sent_messages[0].body


def test_update_incorrect_comments(database, reddit):
	comment_id1 = reddit_test.random_id()
	thread_id1 = reddit_test.random_id()
	comment1 = reddit_test.RedditObject(
		body=f"{static.TRIGGER}! 1 day",
		author="Watchful1",
		created=utils.datetime_now(),
		id=comment_id1,
		link_id="t3_"+thread_id1,
		permalink=f"/r/test/{thread_id1}/_/{comment_id1}/",
		subreddit="test"
	)
	reddit.add_comment(comment1)
	comments.process_comment(comment1.get_ingest_comment(), reddit, database)

	comment_id2 = reddit_test.random_id()
	thread_id2 = reddit_test.random_id()
	comment2 = reddit_test.RedditObject(
		body=f"{static.TRIGGER}! 1 day",
		author="Watchful1",
		created=utils.datetime_now(),
		id=comment_id2,
		link_id="t3_"+thread_id2,
		permalink=f"/r/test/{thread_id2}/_/{comment_id2}/",
		subreddit="test"
	)
	reddit.add_comment(comment2)
	comments.process_comment(comment2.get_ingest_comment(), reddit, database)

	comment_id3 = reddit_test.random_id()
	thread_id3 = reddit_test.random_id()
	comment3 = reddit_test.RedditObject(
		body=f"{static.TRIGGER}! 1 day",
		author="Watchful1",
		created=utils.datetime_now(),
		id=comment_id3,
		link_id="t3_"+thread_id3,
		permalink=f"/r/test/{thread_id3}/_/{comment_id3}/",
		subreddit="test"
	)
	reddit.add_comment(comment3)
	comments.process_comment(comment3.get_ingest_comment(), reddit, database)

	reminders = [
		Reminder(
			source="https://www.reddit.com/message/messages/XXXXX",
			message=utils.reddit_link(comment1.permalink),
			user=database.get_or_add_user("Watchful1"),
			requested_date=utils.parse_datetime_string("2019-01-01 04:00:00"),
			target_date=utils.parse_datetime_string("2019-01-05 05:00:00")
		),
		Reminder(
			source="https://www.reddit.com/message/messages/XXXXX",
			message=utils.reddit_link(comment1.permalink),
			user=database.get_or_add_user("Watchful1"),
			requested_date=utils.parse_datetime_string("2019-01-01 04:00:00"),
			target_date=utils.parse_datetime_string("2019-01-06 05:00:00")
		),
		Reminder(
			source="https://www.reddit.com/message/messages/XXXXX",
			message=utils.reddit_link(comment1.permalink),
			user=database.get_or_add_user("Watchful1"),
			requested_date=utils.parse_datetime_string("2019-01-01 04:00:00"),
			target_date=utils.parse_datetime_string("2019-01-07 05:00:00")
		),
		Reminder(
			source="https://www.reddit.com/message/messages/XXXXX",
			message=utils.reddit_link(comment2.permalink),
			user=database.get_or_add_user("Watchful1"),
			requested_date=utils.parse_datetime_string("2019-01-01 04:00:00"),
			target_date=utils.parse_datetime_string("2019-01-08 05:00:00")
		),
		Reminder(
			source="https://www.reddit.com/message/messages/XXXXX",
			message=utils.reddit_link(comment2.permalink),
			user=database.get_or_add_user("Watchful1"),
			requested_date=utils.parse_datetime_string("2019-01-01 04:00:00"),
			target_date=utils.parse_datetime_string("2019-01-09 05:00:00")
		)
	]
	for reminder in reminders:
		database.add_reminder(reminder)

	comments.update_comments(reddit, database)

	assert "3 OTHERS CLICKED THIS LINK" in reddit.get_comment(comment_id1).get_first_child().body
	assert "2 OTHERS CLICKED THIS LINK" in reddit.get_comment(comment_id2).get_first_child().body
	assert "CLICK THIS LINK" in reddit.get_comment(comment_id3).get_first_child().body


def test_commenting_banned(database, reddit):
	reddit.ban_subreddit("test")

	comment_id = reddit_test.random_id()
	thread_id = reddit_test.random_id()
	comment = reddit_test.RedditObject(
		body=f"{static.TRIGGER}! 1 day",
		author="Watchful1",
		created=utils.datetime_now(),
		id=comment_id,
		link_id="t3_"+thread_id,
		permalink=f"/r/test/{thread_id}/_/{comment_id}/",
		subreddit=reddit.subreddits["test"]
	)
	reddit.add_comment(comment)
	comments.process_comment(comment.get_ingest_comment(), reddit, database)

	assert len(comment.children) == 0
	assert len(reddit.sent_messages) == 1
	assert "I'm not allowed to reply in this subreddit" in reddit.sent_messages[0].body


def test_commenting_locked(database, reddit):
	thread_id = reddit_test.random_id()

	reddit.lock_thread(thread_id)

	comment_id = reddit_test.random_id()
	comment = reddit_test.RedditObject(
		body=f"{static.TRIGGER}! 1 day",
		author="Watchful1",
		created=utils.datetime_now(),
		id=comment_id,
		link_id="t3_"+thread_id,
		permalink=f"/r/test/{thread_id}/_/{comment_id}/",
		subreddit="test"
	)
	reddit.add_comment(comment)
	comments.process_comment(comment.get_ingest_comment(), reddit, database)

	assert len(comment.children) == 0
	assert len(reddit.sent_messages) == 1
	assert "the thread is locked" in reddit.sent_messages[0].body


def test_commenting_deleted(database, reddit):
	comment_id = reddit_test.random_id()
	thread_id = reddit_test.random_id()
	comment = reddit_test.RedditObject(
		body=f"{static.TRIGGER}! 1 day",
		author="Watchful1",
		created=utils.datetime_now(),
		id=comment_id,
		link_id="t3_"+thread_id,
		permalink=f"/r/test/{thread_id}/_/{comment_id}/",
		subreddit="test"
	)
	comments.process_comment(comment.get_ingest_comment(), reddit, database)

	assert len(comment.children) == 0
	assert len(reddit.sent_messages) == 1
	assert "it was deleted before I could get to it" in reddit.sent_messages[0].body


def test_process_recurring_comment_period(database, reddit):
	created = utils.datetime_now()
	username = "Watchful1"
	comment_id = reddit_test.random_id()
	thread_id = reddit_test.random_id()
	comment = reddit_test.RedditObject(
		body=f"{static.TRIGGER_RECURRING}! 1 day",
		author=username,
		created=created,
		id=comment_id,
		link_id="t3_"+thread_id,
		permalink=f"/r/test/{thread_id}/_/{comment_id}/",
		subreddit="test"
	)

	reddit.add_comment(comment)

	comments.process_comment(comment.get_ingest_comment(), reddit, database)
	result = comment.get_first_child().body

	assert "CLICK THIS LINK" in result
	assert "and then every" in result
	assert "`1 day`" in result

	reminders = database.get_all_user_reminders(username)
	assert len(reminders) == 1
	assert reminders[0].user.name == username
	assert reminders[0].message is None
	assert reminders[0].source == utils.reddit_link(comment.permalink)
	assert reminders[0].requested_date == created
	assert reminders[0].target_date == created + timedelta(hours=24)
	assert reminders[0].id is not None
	assert reminders[0].recurrence == "1 day"


def test_process_recurring_comment_time(database, reddit):
	created = utils.parse_datetime_string("2019-01-05 12:00:00")
	utils.debug_time = utils.parse_datetime_string("2019-01-05 12:00:00")
	username = "Watchful1"
	comment_id = reddit_test.random_id()
	thread_id = reddit_test.random_id()
	comment = reddit_test.RedditObject(
		body=f"{static.TRIGGER_RECURRING}! 9 pm",
		author=username,
		created=created,
		id=comment_id,
		link_id="t3_"+thread_id,
		permalink=f"/r/test/{thread_id}/_/{comment_id}/",
		subreddit="test"
	)

	reddit.add_comment(comment)

	comments.process_comment(comment.get_ingest_comment(), reddit, database)
	result = comment.get_first_child().body

	assert "CLICK THIS LINK" in result
	assert "and then every" in result
	assert "9 hours" in result

	reminders = database.get_all_user_reminders(username)
	assert len(reminders) == 1
	assert reminders[0].user.name == username
	assert reminders[0].message is None
	assert reminders[0].source == utils.reddit_link(comment.permalink)
	assert reminders[0].requested_date == created
	assert reminders[0].target_date == created + timedelta(hours=9)
	assert reminders[0].id is not None
	assert reminders[0].recurrence == "9 pm"


def test_fail_recurring_comment(database, reddit):
	created = utils.parse_datetime_string("2019-01-04 12:00:00")
	utils.debug_time = utils.parse_datetime_string("2019-01-04 12:00:00")
	username = "Watchful1"
	comment_id = reddit_test.random_id()
	thread_id = reddit_test.random_id()
	comment = reddit_test.RedditObject(
		body=f"{static.TRIGGER_RECURRING}! 2019-01-05",
		author=username,
		created=created,
		id=comment_id,
		link_id="t3_"+thread_id,
		permalink=f"/r/test/{thread_id}/_/{comment_id}/",
		subreddit="test"
	)

	reddit.add_comment(comment)

	comments.process_comment(comment.get_ingest_comment(), reddit, database)
	assert len(comment.children) == 0


def test_process_cakeday_comment(database, reddit):
	username = "Watchful1"
	user = reddit_test.User(username, utils.parse_datetime_string("2015-05-05 15:25:17").timestamp())
	reddit.add_user(user)
	created = utils.parse_datetime_string("2019-01-05 11:00:00")
	comment_id = reddit_test.random_id()
	thread_id = reddit_test.random_id()
	comment = reddit_test.RedditObject(
		body=f"{static.TRIGGER_CAKEDAY}!",
		author=username,
		created=created,
		id=comment_id,
		link_id="t3_"+thread_id,
		permalink=f"/r/test/{thread_id}/_/{comment_id}/",
		subreddit="test"
	)

	reddit.add_comment(comment)

	utils.debug_time = utils.parse_datetime_string("2019-01-05 12:00:00")
	comments.process_comment(comment.get_ingest_comment(), reddit, database)
	result = comment.get_first_child().body

	assert "to remind you of your cakeday" in result

	reminders = database.get_all_user_reminders(username)
	assert len(reminders) == 1
	assert reminders[0].user.name == username
	assert reminders[0].source == utils.reddit_link(comment.permalink)
	assert reminders[0].requested_date == created
	assert reminders[0].target_date == utils.parse_datetime_string("2019-05-05 15:25:17")
	assert reminders[0].id is not None
	assert reminders[0].recurrence == "1 year"
	assert reminders[0].message == "Happy Cakeday!"


def test_process_mention_single(database, reddit):
	created = utils.datetime_now()
	username = "Watchful1"
	comment_id = reddit_test.random_id()
	thread_id = reddit_test.random_id()
	comment = reddit_test.RedditObject(
		body=f"u/{static.ACCOUNT_NAME} 1 day",
		author=username,
		created=created,
		id=comment_id,
		link_id="t3_"+thread_id,
		permalink=f"/r/test/{thread_id}/_/{comment_id}/",
		subreddit="test"
	)

	reddit.add_comment(comment)

	comments.process_comment(comment.get_ingest_comment(), reddit, database)
	result = comment.get_first_child().body

	assert "CLICK THIS LINK" in result

	reminders = database.get_all_user_reminders(username)
	assert len(reminders) == 1
	assert reminders[0].user.name == username
	assert reminders[0].message is None
	assert reminders[0].source == utils.reddit_link(comment.permalink)
	assert reminders[0].requested_date == created
	assert reminders[0].target_date == created + timedelta(hours=24)
	assert reminders[0].id is not None
	assert reminders[0].recurrence is None


def test_process_mention_single_slash_form(database, reddit):
	created = utils.datetime_now()
	username = "Watchful1"
	comment_id = reddit_test.random_id()
	thread_id = reddit_test.random_id()
	comment = reddit_test.RedditObject(
		body=f"/u/{static.ACCOUNT_NAME} 1 day",
		author=username,
		created=created,
		id=comment_id,
		link_id="t3_"+thread_id,
		permalink=f"/r/test/{thread_id}/_/{comment_id}/",
		subreddit="test"
	)

	reddit.add_comment(comment)

	comments.process_comment(comment.get_ingest_comment(), reddit, database)
	result = comment.get_first_child().body

	assert "CLICK THIS LINK" in result

	reminders = database.get_all_user_reminders(username)
	assert len(reminders) == 1
	assert reminders[0].target_date == created + timedelta(hours=24)
	assert reminders[0].recurrence is None


def test_process_mention_repeat(database, reddit):
	created = utils.datetime_now()
	username = "Watchful1"
	comment_id = reddit_test.random_id()
	thread_id = reddit_test.random_id()
	comment = reddit_test.RedditObject(
		body=f"u/{static.ACCOUNT_NAME} repeat 1 day",
		author=username,
		created=created,
		id=comment_id,
		link_id="t3_"+thread_id,
		permalink=f"/r/test/{thread_id}/_/{comment_id}/",
		subreddit="test"
	)

	reddit.add_comment(comment)

	comments.process_comment(comment.get_ingest_comment(), reddit, database)
	result = comment.get_first_child().body

	assert "CLICK THIS LINK" in result
	assert "and then every" in result
	assert "`1 day`" in result

	reminders = database.get_all_user_reminders(username)
	assert len(reminders) == 1
	assert reminders[0].target_date == created + timedelta(hours=24)
	assert reminders[0].recurrence == "1 day"


def test_process_mention_cakeday(database, reddit):
	username = "Watchful1"
	user = reddit_test.User(username, utils.parse_datetime_string("2015-05-05 15:25:17").timestamp())
	reddit.add_user(user)
	created = utils.parse_datetime_string("2019-01-05 11:00:00")
	comment_id = reddit_test.random_id()
	thread_id = reddit_test.random_id()
	comment = reddit_test.RedditObject(
		body=f"u/{static.ACCOUNT_NAME} cakeday",
		author=username,
		created=created,
		id=comment_id,
		link_id="t3_"+thread_id,
		permalink=f"/r/test/{thread_id}/_/{comment_id}/",
		subreddit="test"
	)

	reddit.add_comment(comment)

	utils.debug_time = utils.parse_datetime_string("2019-01-05 12:00:00")
	comments.process_comment(comment.get_ingest_comment(), reddit, database)
	result = comment.get_first_child().body

	assert "to remind you of your cakeday" in result

	reminders = database.get_all_user_reminders(username)
	assert len(reminders) == 1
	assert reminders[0].target_date == utils.parse_datetime_string("2019-05-05 15:25:17")
	assert reminders[0].recurrence == "1 year"
	assert reminders[0].message == "Happy Cakeday!"


def test_process_mention_case_insensitive(database, reddit):
	created = utils.datetime_now()
	username = "Watchful1"
	comment_id = reddit_test.random_id()
	thread_id = reddit_test.random_id()
	comment = reddit_test.RedditObject(
		body=f"U/{static.ACCOUNT_NAME.upper()} 1 day",
		author=username,
		created=created,
		id=comment_id,
		link_id="t3_"+thread_id,
		permalink=f"/r/test/{thread_id}/_/{comment_id}/",
		subreddit="test"
	)

	reddit.add_comment(comment)

	comments.process_comment(comment.get_ingest_comment(), reddit, database)

	reminders = database.get_all_user_reminders(username)
	assert len(reminders) == 1
	assert reminders[0].target_date == created + timedelta(hours=24)


def test_process_mention_time_on_next_line(database, reddit):
	created = utils.datetime_now()
	username = "Watchful1"
	comment_id = reddit_test.random_id()
	thread_id = reddit_test.random_id()
	comment = reddit_test.RedditObject(
		body=f"u/{static.ACCOUNT_NAME}\n 2 days",
		author=username,
		created=created,
		id=comment_id,
		link_id="t3_"+thread_id,
		permalink=f"/r/test/{thread_id}/_/{comment_id}/",
		subreddit="test"
	)

	reddit.add_comment(comment)

	comments.process_comment(comment.get_ingest_comment(), reddit, database)
	result = comment.get_first_child().body

	assert "Defaulted to one day" not in result

	reminders = database.get_all_user_reminders(username)
	assert len(reminders) == 1
	assert reminders[0].target_date == created + timedelta(days=2)


def test_process_mention_time_after_blank_line(database, reddit):
	created = utils.datetime_now()
	username = "Watchful1"
	comment_id = reddit_test.random_id()
	thread_id = reddit_test.random_id()
	comment = reddit_test.RedditObject(
		body=f"u/{static.ACCOUNT_NAME}\n\n3 days [check this]",
		author=username,
		created=created,
		id=comment_id,
		link_id="t3_"+thread_id,
		permalink=f"/r/test/{thread_id}/_/{comment_id}/",
		subreddit="test"
	)

	reddit.add_comment(comment)

	comments.process_comment(comment.get_ingest_comment(), reddit, database)

	reminders = database.get_all_user_reminders(username)
	assert len(reminders) == 1
	assert reminders[0].target_date == created + timedelta(days=3)
	assert reminders[0].message == "check this"


def process_test_comment(database, reddit, body, username="Watchful1"):
	created = utils.datetime_now()
	comment_id = reddit_test.random_id()
	thread_id = reddit_test.random_id()
	comment = reddit_test.RedditObject(
		body=body,
		author=username,
		created=created,
		id=comment_id,
		link_id="t3_"+thread_id,
		permalink=f"/r/test/{thread_id}/_/{comment_id}/",
		subreddit="test"
	)
	reddit.add_comment(comment)
	comments.process_comment(comment.get_ingest_comment(), reddit, database)
	return created, comment, database.get_all_user_reminders(username)


def linked_mention():
	return f"[u/{static.ACCOUNT_NAME}](https://www.reddit.com/user/{static.ACCOUNT_NAME}/)"


def test_process_mention_linked(database, reddit):
	created, comment, reminders = process_test_comment(database, reddit, f"{linked_mention()} 1 week")

	assert "Defaulted to one day" not in comment.get_first_child().body
	assert len(reminders) == 1
	assert reminders[0].target_date == created + timedelta(days=7)
	assert reminders[0].message is None


def test_process_mention_linked_time_on_next_line(database, reddit):
	created, comment, reminders = process_test_comment(database, reddit, f"{linked_mention()}\n\n2 days")

	assert len(reminders) == 1
	assert reminders[0].target_date == created + timedelta(days=2)


def test_process_mention_linked_with_message(database, reddit):
	created, comment, reminders = process_test_comment(
		database, reddit, f"{linked_mention()} 3 days [check this]")

	assert len(reminders) == 1
	assert reminders[0].target_date == created + timedelta(days=3)
	assert reminders[0].message == "check this"


def test_process_mention_linked_repeat(database, reddit):
	created, comment, reminders = process_test_comment(database, reddit, f"{linked_mention()} repeat 1 day")

	assert len(reminders) == 1
	assert reminders[0].target_date == created + timedelta(hours=24)
	assert reminders[0].recurrence == "1 day"


def test_find_reminder_time_mention_whitespace():
	for mention in [f"u/{static.ACCOUNT_NAME}", linked_mention()]:
		for space in [" ", "\t", " "]:
			time = utils.find_reminder_time(f"{mention}{space}1 week", f"u/{static.ACCOUNT_NAME.lower()}", mention=True)
			assert time == "1 week", repr(mention + space)


def test_find_reminder_time_attached_time_with_text_after():
	time = utils.find_reminder_time(f"!{static.TRIGGER}2days to check this", static.TRIGGER_LOWER)

	assert time == "2days to check this"


def test_process_mention_no_time_defaults(database, reddit):
	created = utils.datetime_now()
	username = "Watchful1"
	comment_id = reddit_test.random_id()
	thread_id = reddit_test.random_id()
	comment = reddit_test.RedditObject(
		body=f"u/{static.ACCOUNT_NAME}",
		author=username,
		created=created,
		id=comment_id,
		link_id="t3_"+thread_id,
		permalink=f"/r/test/{thread_id}/_/{comment_id}/",
		subreddit="test"
	)

	reddit.add_comment(comment)

	comments.process_comment(comment.get_ingest_comment(), reddit, database)

	reminders = database.get_all_user_reminders(username)
	assert len(reminders) == 1
	assert reminders[0].target_date == created + timedelta(hours=24)


def test_process_mention_via_minimal_comment(database, reddit):
	"""End-to-end shape test for the inbox-mention dispatch: process_comment
	accepts a MinimalComment (the duck-type messages.py constructs from a PRAW
	inbox message) and produces a reminder + reply identical to the ingest path."""

	username = "Watchful1"
	created = utils.datetime_now()
	comment_id = reddit_test.random_id()
	thread_id = reddit_test.random_id()

	# The reply step does reddit.get_comment(comment.id), so we need a real
	# RedditObject registered for the reply machinery to find.
	registered = reddit_test.RedditObject(
		body=f"u/{static.ACCOUNT_NAME} 1 day",
		author=username,
		created=created,
		id=comment_id,
		link_id="t3_"+thread_id,
		permalink=f"/r/test/{thread_id}/_/{comment_id}/",
		subreddit="test"
	)
	reddit.add_comment(registered)

	minimal = comments.MinimalComment(
		id=comment_id,
		author=username,
		subreddit="test",
		created_utc=int(created.timestamp()),
		permalink=f"/r/test/{thread_id}/_/{comment_id}/",
		link_id="t3_"+thread_id,
		body=f"u/{static.ACCOUNT_NAME} 1 day",
	)
	comments.process_comment(minimal, reddit, database)

	reminders = database.get_all_user_reminders(username)
	assert len(reminders) == 1
	assert reminders[0].source == utils.reddit_link(minimal.permalink)
	assert "CLICK THIS LINK" in registered.get_first_child().body


def _make_dup_reminder(database, permalink, target_date):
	return Reminder(
		source="https://www.reddit.com/message/messages/XXXXX",
		message=utils.reddit_link(permalink),
		user=database.get_or_add_user("Watchful1"),
		requested_date=utils.parse_datetime_string("2019-01-01 04:00:00"),
		target_date=utils.parse_datetime_string(target_date)
	)


def test_update_comments_suppresses_nudge_for_mention(database, reddit, monkeypatch):
	monkeypatch.setattr(static, "ENCOURAGE_MENTIONS_IN_REPLY", True)
	comment_id = reddit_test.random_id()
	thread_id = reddit_test.random_id()
	comment = reddit_test.RedditObject(
		body=f"u/{static.ACCOUNT_NAME} 1 day",
		author="Watchful1",
		created=utils.datetime_now(),
		id=comment_id,
		link_id="t3_"+thread_id,
		permalink=f"/r/test/{thread_id}/_/{comment_id}/",
		subreddit="test"
	)
	reddit.add_comment(comment)
	comments.process_comment(comment.get_ingest_comment(), reddit, database)

	# first reply should already suppress the nudge
	first_body = comment.get_first_child().body
	assert "is switching to username summons" not in first_body

	# inflate the duplicate count and re-render
	for target in ("2019-01-05 05:00:00", "2019-01-06 05:00:00"):
		database.add_reminder(_make_dup_reminder(database, comment.permalink, target))
	comments.update_comments(reddit, database)

	edited_body = comment.get_first_child().body
	assert "2 OTHERS CLICKED THIS LINK" in edited_body
	assert "is switching to username summons" not in edited_body


def test_update_comments_shows_nudge_for_command(database, reddit, monkeypatch):
	monkeypatch.setattr(static, "ENCOURAGE_MENTIONS_IN_REPLY", True)
	comment_id = reddit_test.random_id()
	thread_id = reddit_test.random_id()
	comment = reddit_test.RedditObject(
		body=f"{static.TRIGGER}! 1 day",
		author="Watchful1",
		created=utils.datetime_now(),
		id=comment_id,
		link_id="t3_"+thread_id,
		permalink=f"/r/test/{thread_id}/_/{comment_id}/",
		subreddit="test"
	)
	reddit.add_comment(comment)
	comments.process_comment(comment.get_ingest_comment(), reddit, database)

	first_body = comment.get_first_child().body
	assert "is switching to username summons" in first_body

	for target in ("2019-01-05 05:00:00", "2019-01-06 05:00:00"):
		database.add_reminder(_make_dup_reminder(database, comment.permalink, target))
	comments.update_comments(reddit, database)

	edited_body = comment.get_first_child().body
	assert "2 OTHERS CLICKED THIS LINK" in edited_body
	assert "is switching to username summons" in edited_body


def test_get_reminder_by_user_source(database):
	source = "https://www.reddit.com/r/test/comments/abc123/_/def456/"
	assert database.get_reminder_by_user_source("Watchful1", source) is None

	database.add_reminder(Reminder(
		source=source,
		message="msg",
		user=database.get_or_add_user("Watchful1"),
		requested_date=utils.parse_datetime_string("2019-01-01 04:00:00"),
		target_date=utils.parse_datetime_string("2019-01-05 04:00:00")
	))
	database.commit()

	assert database.get_reminder_by_user_source("Watchful1", source) is not None
	assert database.get_reminder_by_user_source("Watchful1", source + "x") is None
	assert database.get_reminder_by_user_source("SomeoneElse", source) is None


def _minimal(comment_id, username="Watchful1"):
	thread_id = reddit_test.random_id()
	return comments.MinimalComment(
		id=comment_id,
		author=username,
		subreddit="test",
		created_utc=int(utils.datetime_now().timestamp()),
		permalink=f"/r/test/comments/{thread_id}/_/{comment_id}/",
		link_id="t3_"+thread_id,
		body=f"u/{static.ACCOUNT_NAME} 1 day",
	)


def test_duplicate_mention_unknown_id_is_not_duplicate(database):
	comments.reset_mention_memory()
	assert comments.duplicate_mention_reason(_minimal(reddit_test.random_id()), database) is None


def test_duplicate_mention_memory_counts_repeats(database):
	comments.reset_mention_memory()
	comment_id = reddit_test.random_id()
	minimal = _minimal(comment_id)
	comments.record_processed_mention(comment_id)

	assert comments.duplicate_mention_reason(minimal, database) == ("memory", 1)
	assert comments.duplicate_mention_reason(minimal, database) == ("memory", 2)
	assert comments.duplicate_mention_reason(minimal, database) == ("memory", 3)


def test_duplicate_mention_database_hit_after_memory_cleared(database):
	comments.reset_mention_memory()
	minimal = _minimal(reddit_test.random_id())
	database.add_reminder(Reminder(
		source=utils.reddit_link(minimal.permalink),
		message="msg",
		user=database.get_or_add_user(minimal.author),
		requested_date=utils.parse_datetime_string("2019-01-01 04:00:00"),
		target_date=utils.parse_datetime_string("2019-01-05 04:00:00")
	))
	database.commit()

	assert comments.duplicate_mention_reason(minimal, database) == ("database", 0)


def test_duplicate_mention_database_ignores_other_user(database):
	comments.reset_mention_memory()
	minimal = _minimal(reddit_test.random_id())
	database.add_reminder(Reminder(
		source=utils.reddit_link(minimal.permalink),
		message="msg",
		user=database.get_or_add_user("SomeoneElse"),
		requested_date=utils.parse_datetime_string("2019-01-01 04:00:00"),
		target_date=utils.parse_datetime_string("2019-01-05 04:00:00")
	))
	database.commit()

	assert comments.duplicate_mention_reason(minimal, database) is None


def test_mention_memory_evicts_oldest(database):
	comments.reset_mention_memory()
	first_id = reddit_test.random_id()
	comments.record_processed_mention(first_id)
	for _ in range(comments.MENTION_MEMORY_SIZE):
		comments.record_processed_mention(reddit_test.random_id())

	assert comments.duplicate_mention_reason(_minimal(first_id), database) is None


def test_should_warn_duplicate_cadence():
	assert comments.should_warn_duplicate("memory", 1) is True
	assert comments.should_warn_duplicate("memory", 2) is False
	assert comments.should_warn_duplicate("memory", 59) is False
	assert comments.should_warn_duplicate("memory", 60) is True
	assert comments.should_warn_duplicate("memory", 61) is False
	assert comments.should_warn_duplicate("memory", 120) is True
	assert comments.should_warn_duplicate("database", 0) is True
