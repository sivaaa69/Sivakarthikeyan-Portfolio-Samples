from datetime import datetime, timedelta, timezone
import typing
from werkzeug.wrappers.response import Response
from flask import flash, request, redirect, url_for, session, render_template, Flask
from database import DatabaseHelper

def registerCommunicationsModules(app: Flask, db_helper: DatabaseHelper):
	# MISC FUNCTIONS
	def isLoggedIn() -> bool:
		if ("account_id" in session):
			accountId: str = typing.cast(str, session["account_id"])
			return db_helper.isUserExists(int(accountId))
		return False

	def checkLogin() -> Response | int:
		if (not isLoggedIn()):
			flash("You are not signed in, you cannot do that.", "Error")
			return redirect(url_for("home"))
		accountId: str = typing.cast(str, session["account_id"])
		return int(accountId)
		
	def formatDatetimeString(dts: str) -> str:
		dt: datetime = datetime.strptime(dts, "%Y-%m-%d %H:%M:%S")
		now: datetime = datetime.now(timezone.utc).replace(tzinfo=None)
		delta: timedelta = now - dt
		if (delta.days == 0):
			if (delta.seconds < 60):
				return f"{delta.seconds} seconds ago"
			elif (delta.seconds < 120): # < 2 min
				return f"A minute ago"
			elif (delta.seconds < 3600): # < 1h
				return f"{int(delta.seconds / 60)} minutes ago"
			elif (delta.seconds < 7200): # < 2 hours
				return f"An hour ago"
			else:
				return f"{int(delta.seconds / 3600)} hours ago"
		elif (delta.days == 1):
			return "A day ago"
		elif (delta.days <= 7):
			return f"{delta.days} days ago"

		return dt.strftime("%Y/%m/%d %I:%M %p").lower()

	# SIDEBAR
	@app.route("/sidebar/content")
	def sidebarContent() -> dict[str, list[dict[str, int | str]]]:  # pyright: ignore[reportUnusedFunction]
		trending: list[tuple[int, int, int, str, str]] = db_helper.getTrendingContent()
		latest: list[tuple[int, int, int, str, str]] = db_helper.getLatestContent()

		onlineUsers = db_helper.getOnlineUsers()

		def packThreads(rows: list[tuple[int, int, int, str, str]]) -> list[dict[str, int | str]]:
			out: list[dict[str, int|str]] = []
			for forumId, threadId, authorId, title, createTime in rows:
				out.append({
					"forumId": forumId,
					"forumName": db_helper.getSubforumName(forumId),
					"threadId": threadId,
					"authorId": authorId,
					"authorName": db_helper.getNameOfAccountId(authorId),
					"authorAvi":  db_helper.getAvatar(authorId),
					"title": title,
					"creationTime": formatDatetimeString(createTime),
				})
			return out

		return {
			"trending": packThreads(trending),
			"latest": packThreads(latest),
			"onlineUsers": [
				{"id": uid, "name": uname} for (uid, uname) in (onlineUsers or [])
			],
		}

	@app.route("/notifications/poll")
	def notificationsPoll() -> Response | dict[str, int | bool]:  # pyright: ignore[reportUnusedFunction]
		accountId: Response | int = checkLogin()
		if isinstance(accountId, Response):
			return accountId

		unread: int = db_helper.getUnreadNotificationCount(accountId)
		latestId: int = db_helper.getLatestNotificationId(accountId)

		lastSeenId: int = int(request.args.get("last_id", "0") or "0")
		hasNewUnread: bool = unread > 0 and latestId > lastSeenId

		return {
			"unreadCount": unread,
			"latestId": latestId,
			"hasNewUnread": hasNewUnread
		}

	@app.route("/notifications/list")
	def notificationsList() -> Response | dict[str, list[dict[str, int | str | bool]]]:  # pyright: ignore[reportUnusedFunction]
		accountId: Response | int = checkLogin()
		if isinstance(accountId, Response):
			return accountId

		limit = int(request.args.get("limit", "20") or "20")
		rows = db_helper.getNotifications(accountId, limit=limit)

		return {
			"items": [
				{
					"id": nid,
					"timestamp": formatDatetimeString(ts),
					"seen": bool(seen),
					"messageHtml": msg
				}
				for (nid, ts, seen, msg) in rows
			]
		}

	@app.route("/notifications/mark_all_seen", methods=["POST"])
	def notificationsMarkAllSeen() -> Response | dict[str, bool]:  # pyright: ignore[reportUnusedFunction]
		accountId: Response | int = checkLogin()
		if isinstance(accountId, Response):
			return accountId

		db_helper.markAllNotificationsSeen(accountId)
		return {"ok": True}

	# FORUM RELATED
	@app.route('/forum/<int:forum_id>')
	def forum(forum_id: int) -> Response | str: # pyright: ignore[reportUnusedFunction]
		if (not forum_id in db_helper.getSubforums().keys()):
			flash("That subforum does not exist.", "Error")
			return redirect(url_for("home"))

		displayNewPostButton = isLoggedIn()

		def handleThreads(
			threadId: int, title: str, authorId: int, createTime: str, views: int
		) -> tuple[int, str, int, str, str, str, str, int, int, str]:
			authorName: str = db_helper.getNameOfAccountId(authorId)
			
			lastReplyAuthor, lastReplyDate = db_helper.getThreadLastReplyInfo(
				threadId
			)
			createTime= formatDatetimeString(createTime)
			lastReplyDate: str = formatDatetimeString(lastReplyDate)
			replyCount: int = db_helper.getCountThreadReplies(threadId)

			avatar: str = db_helper.getAvatar(authorId)

			data: tuple[int, str, int, str, str, str, str, int, int, str] = (
				threadId,
				title,
				authorId,
				authorName,
				createTime,
				lastReplyAuthor,
				lastReplyDate,
				views,
				replyCount,
				avatar
			)
			
			return data

		normalThreadData: list[
			tuple[int, str, int, str, str, str, str, int, int, str]
		] = []
		for threadId, title, authorId, createTime, views in \
		  db_helper.getSubforumNormalThreads(forum_id):
			normalThreadData.append(
				handleThreads(threadId, title, authorId, createTime, views)
			)

		pinnedThreadData: list[
			tuple[int, str, int, str, str, str, str, int, int, str]
		] = []
		for threadId, title, authorId, createTime, views in \
		  db_helper.getSubforumPinnedThreads(forum_id):
			pinnedThreadData.append(
				handleThreads(threadId, title, authorId, createTime, views)
			)

		forumName: str = db_helper.getSubforumName(forum_id)
		return render_template(
			'forum.html',
			displayNewPostButton=displayNewPostButton,
			normalThreadData=normalThreadData,
			pinnedThreadData=pinnedThreadData,
			forum_id=forum_id,
			forumName=forumName
		)

	@app.route("/newpost", methods=["GET", "POST"])
	def newpost() -> Response | str: # pyright: ignore[reportUnusedFunction]
		subforums: dict[int, str] = db_helper.getSubforums()
		authorId: Response | int = checkLogin()
		if (isinstance(authorId, Response)):
			return authorId
		
		if (request.method == "POST"):
			forumId: int = int(request.form["subforum-post-choice"])
			title: str = request.form["thread-title"]
			content: str = request.form["thread-content"]

			if (not forumId in db_helper.getSubforums().keys()):
				flash("That subforum does not exist.", "Error")
				return redirect(url_for("newpost"))

			shouldPin: bool = ("should-pin" in request.form)
			if (db_helper.getAccountRole(authorId) !=  "admin" and shouldPin):
				flash(
				"Only admins are allowed to pin posts", 
				"Error"
				)
				return redirect(url_for("newpost"))

			if (len(title) > 128):
				flash(
				"Title should not be longer than 128 characters!", 
				"Warning"
				)
				return redirect(url_for("newpost"))
			if (len(content) > 4096):
				flash(
				"Your post should not exceed 4096 characters. "+\
					"Try splitting your content into parts, and post them "+\
					"separately.", 
				"Warning"
				)
				return redirect(url_for("newpost"))

			threadId: int | None = db_helper.createThread(
				forumId, authorId, title, content, shouldPin
			)
			assert threadId is not None

			return redirect(url_for("thread", thread_id=threadId))

		defaultChoice = request.args.get("defaultchoice")
		showPin: bool = False
		if (db_helper.getAccountRole(authorId) ==  "admin"):
			showPin = True 

		return render_template(
			"newpost.html", 
			subforums=subforums,
			defaultChoice=defaultChoice,
			showPin=showPin
		)

	@app.route("/thread/<int:thread_id>", methods=["GET", "POST"])
	def thread(thread_id: int) -> Response | str: # pyright: ignore[reportUnusedFunction]
		posts: list[tuple[int, int, str, int, int, int, str]] \
			= db_helper.getThreadPosts(thread_id)
		
		if (not posts):
			flash(
				"The thread does not exist or may have been deleted.", 
				"Error"
			)
			return redirect(url_for("home"))

		db_helper.incrementThreadView(thread_id)

		displayReplySection = False
		accId: int|None = None
		isAdmin: bool = False
		if (isLoggedIn()): 
			displayReplySection = True
			accId = typing.cast(int, session["account_id"])
			isAdmin = db_helper.getAccountRole(accId) == "admin"

		postInfo: list[
			tuple[
				int, str, str, bool, str, str, int, int, int, int, int, str, 
				str, str, bool, str|None
			]
		] = []
		for post in posts:
			postId: int = post[0]
			authorId: int = post[1]
			username: str = db_helper.getNameOfAccountId(authorId)
			content: str = post[2]
			timestamp: str = formatDatetimeString(post[6])

			joinDate: str = ''
			biography: str = ''
			postCount: int = 0
			repCount: int = 0
			joinDate, postCount, repCount, biography =  \
				db_helper.getAuthorInfoForum(authorId)
			joinDate = formatDatetimeString(joinDate)

			likeCount: int = post[3]
			heartCount: int = post[4]
			smileCount: int = post[5]

			avatar: str = db_helper.getAvatar(authorId)
			role: str = db_helper.getAccountRole(authorId)
			isOnline = db_helper.isUserOnline(authorId)

			myReaction: str|None = None
			isByUser: bool = False
			if (displayReplySection):
				assert accId is not None
				isByUser = (authorId == accId)
				myReaction = db_helper.getUserReactionToPost(
					postId, accId
				)

			postInfo.append((
				postId, username, content, isByUser, timestamp,
				joinDate, postCount, repCount,
				likeCount, heartCount, smileCount,
				biography, avatar, role, isOnline, myReaction
			))

		if (request.method == "POST"):
			accountId: Response | int = checkLogin()
			if (isinstance(accountId, Response)):
				return accountId

			if ("edit-post-id" in request.form and "edit-content" in request.form):
				postId = int(request.form["edit-post-id"])
				if (
					db_helper.getPostAuthor(postId) != accountId and
					not isAdmin
				):
					flash(
						"You are not the author of that post," +\
							" you cannot do that.", "Error"
					)
				else:
					newContent: str = request.form["edit-content"]
					db_helper.editThreadPost(postId, thread_id, newContent)
					flash("Post edited.", "Success")
				return redirect(url_for("thread", thread_id=thread_id))

			if ("delete-post-id" in request.form):
				postId = int(request.form["delete-post-id"])
				if (
					db_helper.getPostAuthor(postId) != accountId and
					not isAdmin
				):
					flash(
						"You are not the author of that post," +\
							" you cannot do that.", "Error"
					)
				else:
					postId = int(request.form["delete-post-id"])
					db_helper.deleteThreadPost(postId, thread_id)

					flash("Post deleted.", "Info")
				return redirect(url_for("thread", thread_id=thread_id))

			if ("reply-content" in request.form):
				replyContent: str = request.form["reply-content"]
				if (len(replyContent) > 2000):
					flash(
					"Your post should not exceed 2000 characters. "+\
						"Try splitting your content into parts, and post them "+\
						"separately.", 
						"Warning"
					)
				else:
					db_helper.addReplyToThread(
						thread_id, accountId, replyContent
					)
					db_helper.createNewThreadReplyNotif(accountId, thread_id)
				return redirect(url_for("thread", thread_id=thread_id))

			if ("react-post-id" in request.form and "react-type" in request.form):
				reactPostId: int = int(request.form["react-post-id"])
				if (db_helper.getPostAuthor(reactPostId) == accountId):
					flash("You cannot react to your own message!", "Error")
				else:
					reactType: str = request.form["react-type"]  # 'like' | 'heart' | 'smile'
					db_helper.reactToPost(reactPostId, accountId, reactType)
				return redirect(url_for("thread", thread_id=thread_id))

		forumId, forumName, title = db_helper.getThreadMetadata(thread_id)

		return render_template(
			"thread.html", 
			postInfo=postInfo,
			displayReplySection=displayReplySection,
			forumId=forumId,
			forumName=forumName,
			title=title,
			isAdmin=isAdmin
		)

	# MESSAGING
	@app.route('/messages', methods=["GET", "POST"])
	def messages() -> Response | str: # pyright: ignore[reportUnusedFunction]
		accountId: Response | int = checkLogin()
		if (isinstance(accountId, Response)):
			return accountId

		if (request.method == "POST"):
			if ("member-ids" in request.form 
			and "group-name" in request.form
			and request.form["member-ids"] != ''):
				try:
					memberIdsToAdd: list[int] = [int(i) 
						for i in request.form["member-ids"].split(',')
					]
				except ValueError:
					flash(f"Member list is malformed!", "Error")
					return redirect(url_for("messages"))

				for id in memberIdsToAdd:
					if (not db_helper.isUserExists(id)):
						flash(f"User of id {id} does not exist.", "Error")
						return redirect(url_for("messages"))

				createdGroupId: int | None = db_helper.createMessageGroup(
					request.form["group-name"]
				)
				if (createdGroupId is None):
					flash(f"Failed to create group.", "Error")
					return redirect(url_for("messages"))

				for id in memberIdsToAdd:
					db_helper.addMemberMessageGroup(createdGroupId, id)
				db_helper.addMemberMessageGroup(createdGroupId, accountId)

			# send message
			if ("send-content" in request.form and "group-id" in request.form):
				sendGroupId: int = int(request.form["group-id"])
				content: str = request.form.get("send-content", "").strip()

				if (not db_helper.isUserMemberofMessageGroup(sendGroupId, accountId)):
					flash("You are not a member of that group.", "Error")
					return redirect(url_for("messages"))

				if (content):
					if (len(content) > 512):
						flash("Messages can only be 512 characters long!", "Error")
						return redirect(url_for("messages"))

					db_helper.sendMessage(sendGroupId, accountId, content)

				return redirect(url_for("messages", group_id=sendGroupId))

			# leaving groups
			if ("leave-group-id" in request.form):
				leaveGroupId = int(request.form["leave-group-id"])

				db_helper.sendMessage(
					leaveGroupId,
					-1,
					f"{db_helper.getNameOfAccountId(accountId)} left the group."
				)

				if db_helper.isUserMemberofMessageGroup(leaveGroupId, accountId):
					db_helper.removeMemberMessageGroup(leaveGroupId, accountId)
					flash("You left the group.", "Success")

				return redirect(url_for("messages"))

			# add ppl to existing grp
			if (
				"add-member-ids" in request.form and 
				"add-member-group-id" in request.form
			):
				groupId: int = int(request.form["add-member-group-id"])

				if not db_helper.isUserMemberofMessageGroup(groupId, accountId):
					flash("You are not a member of that group.", "Error")
					return redirect(url_for("messages"))

				raw: str = request.form.get("add-member-ids", "").strip()
				if not raw:
					flash("No members selected.", "Warning")
					return redirect(
						url_for("messages", group_id=groupId)
					)

				newMemberIdsToAdd: list[int] = [int(x) for x in raw.split(",")
					if x.strip().isdigit()
				]

				# validate + add
				hasAdded = False
				for uid in newMemberIdsToAdd:
					if not db_helper.isUserExists(uid):
						continue
					if db_helper.isUserMemberofMessageGroup(groupId, uid):
						continue
					db_helper.addMemberMessageGroup(groupId, uid)
					hasAdded = True

				if (hasAdded):
					db_helper.sendMessage(
						groupId, -1, 
						"New member(s) were added to the group."
					)

				flash("Members added.", "Success")
				return redirect(url_for("messages", group_id=groupId))

		activeGroup: int | None = None
		if (request.args.get("group_id")):
			try:
				activeGroup = int(request.args.get("group_id", ""))
			except ValueError:
				activeGroup = None

		groupIds: list[int] = db_helper.getMessageGroupsOfUser(accountId)
		groups: list[dict[str, int|str]] = []
		for gid in groupIds:
			grpName: str = db_helper.getMessageGroupName(gid)
			pic: str = db_helper.getAutoGeneratedMessageGroupPicture(gid, accountId)
			lastMessage: str = db_helper.getLastMessage(gid)
			lastModified: str = formatDatetimeString(
				db_helper.getLastMessageGroupModificationTime(gid)
			)
			
			group: dict[str, int | str] = {
				"id": gid,
				"name": grpName,
				"avatar": pic,
				"lastMessage": lastMessage,
				"lastModified": lastModified
			}
			groups.append(group)
	
		# default to first group if none selected
		if (activeGroup is None and len(groupIds) > 0):
			activeGroup = groupIds[0]
	
		groupName: str = ""
		msgs: list[dict[str, str | bool | int]] = []

		if (not activeGroup is None):
			if (not db_helper.isUserMemberofMessageGroup(activeGroup, accountId)):
				activeGroup = None
			else:
				groupName = db_helper.getMessageGroupName(activeGroup)
				rawMessages: list[tuple[int, str]] = db_helper.getMessages(activeGroup)
				for authorId, content in rawMessages:
					name: str = '' if authorId == -1 \
						else db_helper.getNameOfAccountId(authorId)

					msgs.append({
						"id": authorId,
						"author": name,
						"content": content,
						"mine": (authorId == accountId)
					})

		groupMembers: list[dict[str, int|str]] = []
		if activeGroup:
			uids: list[int] = db_helper.getMessageGroupMembers(activeGroup)
			for uid in uids:
				groupMembers.append({
					"name": db_helper.getNameOfAccountId(uid),
					"avatar": db_helper.getAvatar(uid),
					"isOnline": db_helper.isUserOnline(uid)
				})

		return render_template(
			"messages.html",
			groups=groups,
			activeGroup=activeGroup,
			groupName=groupName,
			messages=msgs,
			groupMembers=groupMembers
		)

	@app.route("/messages/sidebar")
	def messagesSidebar() -> dict[str, list[dict[str, int|str]]]:  # pyright: ignore[reportUnusedFunction]
		accountId: Response | int = checkLogin()
		if isinstance(accountId, Response):
			return {"groups": []}

		groupIds: list[int] = db_helper.getMessageGroupsOfUser(accountId)

		out: list[dict[str, int|str]] = []
		for gid in groupIds:
			out.append({
				"id": gid,
				"name": db_helper.getMessageGroupName(gid),
				"avatar": db_helper.getAutoGeneratedMessageGroupPicture(gid, accountId),
				"lastMessage": db_helper.getLastMessage(gid),
				"lastModified": formatDatetimeString(db_helper.getLastMessageGroupModificationTime(gid))
			})
		return {"groups": out}

	@app.route("/messages/group_members")
	def fetchGroupMembers() -> dict[str, list[dict[str, int|str|bool]]]:  # pyright: ignore[reportUnusedFunction]
		groupId: int = int(request.args.get("group_id",-1))
		accountId: int = int(session.get("account_id", -1))

		if (groupId < 0 or accountId < 0):
			return {"members": []}

		if (not db_helper.isUserMemberofMessageGroup(groupId, accountId)):
			return {"members": []}

		memberIds: list[int] = db_helper.getMessageGroupMembers(groupId)

		members: list[dict[str, int|str|bool]] = []
		for uid in memberIds:
			members.append({
				"id": uid,
				"name": db_helper.getNameOfAccountId(uid),
				"avatar": db_helper.getAvatar(uid) or "default_avatar.png",
				"isOnline": db_helper.isUserOnline(uid)
			})

		return {"members": members}

	@app.route("/messages/fetch")
	def fetchMessages() -> dict[str, list[None | dict[str, bool|int|str]]]: # pyright: ignore[reportUnusedFunction]
		groupId = int(request.args.get("group_id", "-1"))
		accountId = int(session.get("account_id", -1))

		if not db_helper.isUserMemberofMessageGroup(groupId, accountId):
			return {"messages": []}

		raw: list[tuple[int, str]] = db_helper.getMessages(groupId)
		out: list[None | dict[str, bool|int|str]] = []

		for authorId, content in raw:
			if authorId == -1:
				out.append({"system": True, "content": content})
			else:
				out.append({
					"system": False,
					"author": db_helper.getNameOfAccountId(authorId),
					"content": content,
					"mine": authorId == accountId
				})

		return {"messages": out}

	@app.route("/messages/search_user", methods=["POST"])
	def searchUser() -> dict[str,  list[dict[str, int|str]]]: # pyright: ignore[reportUnusedFunction]
		username: str = request.form.get("username", "").strip()

		if (not username):
			return {"results": []}

		idsUsernames: list[tuple[int, str]] = db_helper.getPossibleAccountIdsFromUsername(
			username, 
			int(typing.cast(str, session["account_id"])) \
				if ("account_id" in session) else -1
		)

		results: list[dict[str, int|str]] = []

		for idUsername in idsUsernames:
			avatar: str = db_helper.getAvatar(accountId=idUsername[0]) 

			results.append({
				"id": idUsername[0],
				"avatar": avatar,
				"username": idUsername[1]
			})

		return {"results": results}

	@app.route("/messages/activity_poll")
	def messageActivityPoll() -> Response | dict[str, int | str]:  # pyright: ignore[reportUnusedFunction]
		accountId: Response | int = checkLogin()
		if isinstance(accountId, Response):
			return accountId

		# suppress counts if on messages page
		onMessagesPage = request.args.get("on_messages", "0") == "1"
		if onMessagesPage:
			db_helper.markAllMessageActivitySeen(accountId)
			return {
				"unseenCount": 0,
				"latestActivityTime": db_helper.getLatestMessageActivityTimeForUser(accountId)
			}

		unseen: int = db_helper.getUnseenMessageActivityCount(accountId)
		latestTime: str = db_helper.getLatestMessageActivityTimeForUser(accountId)

		return {
			"unseenCount": unseen,
			"latestActivityTime": latestTime
		}

	@app.route("/messages/activity_mark_seen", methods=["POST"])
	def messageActivityMarkSeen() -> Response | dict[str, bool]:  # pyright: ignore[reportUnusedFunction]
		accountId: Response | int = checkLogin()
		if isinstance(accountId, Response):
			return accountId

		db_helper.markAllMessageActivitySeen(accountId)
		return {"ok": True}
