import html
import sqlite3
from sqlite3 import Connection, Cursor
import typing
from datetime import datetime, date
import builtInData
import hashlib
import secrets

class DatabaseHelper:
	def __init__(self, db_name='travelwebapp_accounts.db'):
		self.db_name = db_name
		self.init_database()

	def init_database(self):
		"""Initialize database, create accounts, support_requests, groups, account-to-group linkage table if it doesn't exist and comments"""
		conn = sqlite3.connect(self.db_name)
		cursor = conn.cursor()
		cursor.execute("PRAGMA foreign_keys = ON")



		# You Sae's tables
		cursor.execute('''
			CREATE TABLE IF NOT EXISTS accounts (
				account_id INTEGER PRIMARY KEY AUTOINCREMENT,
				name TEXT NOT NULL,
				DOB TEXT NOT NULL,
				contact_number TEXT NOT NULL,
				email TEXT NOT NULL UNIQUE,
				password TEXT NOT NULL,
				gender TEXT NOT NULL,
				travel_level TEXT,
				bucket_list TEXT,
				bio TEXT,
				profile_picture TEXT DEFAULT "../default_avatar.png",
				reputation INTEGER DEFAULT 0,
				role TEXT NOT NULL DEFAULT 'youth',
				account_creation DATETIME DEFAULT CURRENT_TIMESTAMP,
				last_online DATETIME
			)
			'''
		)
		# Reputation and account_creation attributes is done by John for his features
		
		cursor.execute('''
			CREATE TABLE IF NOT EXISTS support_requests (
				request_id INTEGER PRIMARY KEY AUTOINCREMENT,
				name TEXT NOT NULL,
				email TEXT NOT NULL,
				problem TEXT NOT NULL,
				status TEXT DEFAULT 'Pending',
				created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
			)
			'''
		)

		cursor.execute('''
			CREATE TABLE IF NOT EXISTS groups (
				group_id INTEGER PRIMARY KEY AUTOINCREMENT,
				owner_id INTEGER NOT NULL,
				message_group_id INTEGER,
				group_name TEXT NOT NULL UNIQUE,
				travel_type TEXT NOT NULL,
				max_participants INTEGER NOT NULL,
				description TEXT,
				FOREIGN KEY (owner_id) REFERENCES accounts(account_id) ON DELETE CASCADE,
				FOREIGN KEY (message_group_id) REFERENCES message_groups(group_id) ON DELETE SET NULL
			)
			'''
		)

		cursor.execute('''
			CREATE TABLE IF NOT EXISTS account_groups (
				account_groups_id INTEGER PRIMARY KEY AUTOINCREMENT,
				account_id INTEGER NOT NULL,
				group_id INTEGER NOT NULL,
				FOREIGN KEY (account_id) REFERENCES accounts(account_id) ON DELETE CASCADE,
				FOREIGN KEY (group_id) REFERENCES groups(group_id) ON DELETE CASCADE,
				UNIQUE(account_id, group_id)
			)
			'''
		)



		# John's tables
		_=cursor.execute("""
			CREATE TABLE IF NOT EXISTS message_groups (
				group_id INTEGER PRIMARY KEY AUTOINCREMENT,
				group_name TEXT NOT NULL,
				modification_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
			)
		""")

		_=cursor.execute("""
			CREATE TABLE IF NOT EXISTS message_group_members (
				group_id INTEGER NOT NULL,
				account_id INTEGER NOT NULL,
				FOREIGN KEY (group_id) REFERENCES message_groups(group_id) ON DELETE CASCADE,
				FOREIGN KEY (account_id) REFERENCES accounts(account_id) ON DELETE CASCADE,
				PRIMARY KEY (group_id, account_id)
			)
		""")
		
		_=cursor.execute("""
			CREATE TABLE IF NOT EXISTS messages (
				message_id INTEGER PRIMARY KEY AUTOINCREMENT,
				group_id INTEGER NOT NULL,
				account_id INTEGER NOT NULL,
				content TEXT NOT NULL,
				FOREIGN KEY (group_id) REFERENCES message_groups(group_id) ON DELETE CASCADE
			)
		""")

		_=cursor.execute("""
			CREATE TABLE IF NOT EXISTS subforum (
				forum_id INTEGER PRIMARY KEY AUTOINCREMENT,
				forum_name TEXT NOT NULL,
				forum_description TEXT NOT NULL
			)
		""")

		_=cursor.execute("""
			CREATE TABLE IF NOT EXISTS threads (
				thread_id INTEGER PRIMARY KEY AUTOINCREMENT,
				forum_id INTEGER NOT NULL,
				title TEXT NOT NULL,
				author_id INTEGER NOT NULL,
				creation_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
				modification_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
				views INTEGER NOT NULL DEFAULT 0,
				pinned_status BOOL NOT NULL DEFAULT 0,
				FOREIGN KEY (forum_id) REFERENCES subforum(forum_id) ON DELETE CASCADE
			)
		""")

		_=cursor.execute("""
			CREATE TABLE IF NOT EXISTS posts (
				post_id INTEGER PRIMARY KEY AUTOINCREMENT,
				thread_id INTEGER NOT NULL,
				author_id INTEGER NOT NULL,
				content TEXT NOT NULL,
				react_like INTEGER NOT NULL DEFAULT 0,
				react_heart INTEGER NOT NULL DEFAULT 0,
				react_smile INTEGER NOT NULL DEFAULT 0,
				creation_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
				FOREIGN KEY (thread_id) REFERENCES threads(thread_id) ON DELETE CASCADE
			)
		""")

		_=cursor.execute("""
			CREATE TABLE IF NOT EXISTS post_reactions (
				post_id INTEGER NOT NULL,
				reactor_id INTEGER NOT NULL,
				reaction_type TEXT NOT NULL CHECK(reaction_type IN ('like','heart','smile')),
				PRIMARY KEY (post_id, reactor_id),
				FOREIGN KEY (post_id) REFERENCES posts(post_id) ON DELETE CASCADE
			)
		""")

		_=cursor.execute("""
			CREATE TABLE IF NOT EXISTS notifications (
				notification_id INTEGER PRIMARY KEY AUTOINCREMENT,
				for_user_id INTEGER NOT NULL,
				timestamp DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
				has_seen_flag BOOL NOT NULL DEFAULT 0,
				message TEXT NOT NULL,
				FOREIGN KEY (for_user_id) REFERENCES accounts(account_id) ON DELETE CASCADE
			)
		""")

		_=cursor.execute("""
			CREATE TABLE IF NOT EXISTS message_activity_seen (
				account_id INTEGER PRIMARY KEY,
				last_seen_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
				FOREIGN KEY (account_id) REFERENCES accounts(account_id) ON DELETE CASCADE
			);
		""")
		
		_=cursor.execute("""
			INSERT OR IGNORE INTO subforum (
				forum_id,
				forum_name,
				forum_description
			) VALUES (
				0,
				'Travels', 
				'Talk about past and future travels anywhere and anytime in the world'
			)
		""")

		_=cursor.execute("""
			INSERT OR IGNORE INTO subforum (
				forum_id,
				forum_name,
				forum_description
			) VALUES (
				1,
				'Our Journal', 
				'You can discuss anything here. Daily happenings, updates, etc'
			) 
		""")



		# Isaac's tables
		cursor.execute('''
			CREATE TABLE IF NOT EXISTS event_list (
				event_id INTEGER PRIMARY KEY AUTOINCREMENT,
				event_name VARCHAR(50) NOT NULL,
				description VARCHAR(2000) NOT NULL,
				criteria VARCHAR(100),
				location VARCHAR(100),
				start_date DATE NOT NULL,
				end_date DATE NOT NULL,
				group_id INTEGER
			)
			'''
		)



		# Siva's Tables
		cursor.execute('''
			CREATE TABLE IF NOT EXISTS stories (
				story_id INTEGER PRIMARY KEY AUTOINCREMENT,
				title TEXT NOT NULL,
				date TEXT NOT NULL,
				description TEXT NOT NULL,
				account_id INTEGER NOT NULL,
				sentiment TEXT,
				image_file TEXT,
				latitude REAL,
				longitude REAL,
				todays_image_file TEXT,  -- [NEW] For the "Today's View" photo
				todays_comment TEXT      -- [NEW] For the "Today's View" comment
			)
		''')
				 
		cursor.execute('''
			CREATE TABLE IF NOT EXISTS Comment (
				comment_id INTEGER PRIMARY KEY AUTOINCREMENT,
				story_id INTEGER NOT NULL,
				user_id INTEGER NOT NULL,
				comment_text TEXT NOT NULL,
				timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
				FOREIGN KEY(story_id) REFERENCES stories(story_id) ON DELETE CASCADE,
				FOREIGN KEY(user_id) REFERENCES accounts(account_id) ON DELETE CASCADE
			)
		''')

		cursor.execute('''
			CREATE TABLE IF NOT EXISTS story_likes (
				story_id INTEGER NOT NULL,
				user_id INTEGER NOT NULL,
				PRIMARY KEY (story_id, user_id),
				FOREIGN KEY (story_id) REFERENCES stories (story_id) ON DELETE CASCADE,
				FOREIGN KEY (user_id) REFERENCES accounts (account_id) ON DELETE CASCADE
			)
		''')
		
		self.permanent_builtin_data(cursor, conn)
		conn.commit()
		conn.close()



	# You Sae's database functions
	@staticmethod
	def hash_password(password):
		"""Hash all passwords using SHA-256 with salt and PBKDF2"""
		salt = secrets.token_hex(16)
		pwd_hash = hashlib.pbkdf2_hmac('sha256', password.encode('utf-8'), salt.encode('utf-8'), 100000)
		return f"{salt}${pwd_hash.hex()}"

	@staticmethod
	def verify_password(password, hashed):
		"""Check if password matches the hashed version"""
		try:
			salt, stored_hash = hashed.split('$')
			pwd_hash = hashlib.pbkdf2_hmac('sha256', password.encode('utf-8'), salt.encode('utf-8'), 100000)
			return pwd_hash.hex() == stored_hash
		except:
			return False

	def permanent_builtin_data(self, cursor, conn):
		# John (hack to prevent reinserting permanent data if its already initialized)
		cursor.execute(
			"""
			SELECT EXISTS(
				SELECT name 
				FROM sqlite_master 
				WHERE type='table' AND name='has_init_const_data'
			)
			"""
		)
		hasAlreadyInitializedPermanentData = cursor.fetchone()[0]
		if (hasAlreadyInitializedPermanentData): return

		# Accounts
		hashed_users = []
		for user in builtInData.users:
			user_list = list(user)
			user_list[4] = self.hash_password(user_list[4])
			hashed_users.append(tuple(user_list))
		
		cursor.executemany("""
			INSERT OR IGNORE INTO accounts (
				name, DOB, contact_number, email, password, gender, role, reputation, travel_level, bucket_list, bio
			) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
		""", hashed_users)

		# Groups
		cursor.execute("""
			SELECT account_id, email
			FROM accounts
		""")
		rows = cursor.fetchall()
		account_to_id = {}
		for account_id, email in rows:
			account_to_id[email] = account_id

		groups_to_insert = []
		for owner_email, group_name, travel_type, max_participants, description in builtInData.groups:
			owner_id = account_to_id[owner_email]
			if owner_id is None:
				print(f"Warning: owner email ({owner_email}) not found, skipping group ({group_name})")
				continue
			groups_to_insert.append((owner_id, group_name, travel_type, max_participants, description))

		conn.commit() # flush the previous so we wont get into a deadlock
		
		# John message group function:
		for group in groups_to_insert:
			msgGrp = self.createMessageGroup(group[1])
			grp=  list(group)
			grp.append(msgGrp)
			grp = tuple(grp)

			# You Sae group function:
			cursor.execute("""
				INSERT OR IGNORE INTO groups (
					owner_id, group_name, travel_type, max_participants, description, message_group_id
				) VALUES (?, ?, ?, ?, ?, ?)
			""", grp)

			conn.commit() # also keep flushing so we wont deadlock w/ `createMsgGrp`

		# Accounts into Groups
		cursor.execute("SELECT group_id, group_name, message_group_id FROM groups")
		group_rows = cursor.fetchall()
		group_to_id = {}
		for group_id, group_name, message_group_id in group_rows:
			group_to_id[group_name] = (group_id, message_group_id)

		account_groups_to_insert = []
		for email, group_name in builtInData.account_groups:
			account_id = account_to_id[email]
			group_id = group_to_id[group_name][0]

			# John's message group functions
			message_group_id = group_to_id[group_name][1]
			self.addMemberMessageGroup(message_group_id, account_id)

			account_groups_to_insert.append((account_id, group_id))

		cursor.executemany("""
			INSERT OR IGNORE INTO account_groups (account_id, group_id)
			VALUES (?, ?)
		""", account_groups_to_insert)

		cursor.execute("CREATE TABLE has_init_const_data (id INTEGER)")

	def insert_account(self, name, DOB, contact_number, email, password, gender, travel_level=None, bucket_list=None, bio=None, profile_picture=None):
		"""Insert a new account into the accounts table"""
		email = email.lower()
		conn = sqlite3.connect(self.db_name)
		cursor = conn.cursor()

		# John's default profile picture function:
		if (profile_picture is None):
			profile_picture = "../default_avatar.png"

		if isinstance(DOB, str):
			for fmt in ('%Y-%m-%d', '%a, %d %b %Y %H:%M:%S %Z', '%a, %d %b %Y %H:%M:%S GMT'):
				try:
					dob_date = datetime.strptime(DOB, fmt).date()
					break
				except ValueError:
					continue
			else:
				raise ValueError(f"Date format not recognized: {DOB}")
		else:
			dob_date = DOB
		
		today = date.today()
		age = today.year - dob_date.year - ((today.month, today.day) < (dob_date.month, dob_date.day))
		if age >= 60:
			role='senior'
		else:
			role='youth'
		
		DOB = DOB.strftime('%Y-%m-%d')

		cursor.execute('''
			INSERT INTO accounts (name, DOB, contact_number, email, password, gender, travel_level, bucket_list, bio, profile_picture, role)
			VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
		''', (name, DOB, contact_number, email, self.hash_password(password), gender, travel_level, bucket_list, bio, profile_picture, role))

		account_id = cursor.lastrowid
		conn.commit()
		conn.close()

		return account_id

	def get_account_by_id(self, account_id): 
		"""Retrieve a specific account by ID""" 
		conn = sqlite3.connect(self.db_name) 
		cursor = conn.cursor() 
		
		cursor.execute('''
			SELECT * FROM accounts WHERE account_id = ?
		''', (account_id,))

		account_data = cursor.fetchone()		 
		conn.close() 

		return account_data

	def get_account_by_email(self, email):
		"""Retrieve a specific account by email"""
		email = email.lower()
		conn = sqlite3.connect(self.db_name)
		cursor = conn.cursor()

		cursor.execute('''
			SELECT * FROM accounts WHERE email = ?
		''', (email,))
		
		account_data = cursor.fetchone()
		conn.close()

		return account_data

	def get_all_accounts(self):
		"""Retrievea all accounts"""
		conn = sqlite3.connect(self.db_name)
		cursor = conn.cursor()

		cursor.execute('''
			SELECT * FROM accounts ORDER BY account_id
		''')
		
		accounts_data = cursor.fetchall()
		conn.close()

		return accounts_data
	
	def check_account(self, email, password):
		"""Return account data row if email and password match, else None"""
		email = email.lower()
		conn = sqlite3.connect(self.db_name)
		cursor = conn.cursor()
		
		cursor.execute('''
			SELECT * 
			FROM accounts 
			WHERE email = ?
		''', (email,))
		
		account_data = cursor.fetchone()
		conn.close()

		if account_data and self.verify_password(password, account_data[5]):
			return account_data
		return None

	def update_account_password(self, email, new_password):
		"""Update the password for an account by email"""
		email = email.lower()
		conn = sqlite3.connect(self.db_name)
		cursor = conn.cursor()

		cursor.execute('''
			UPDATE accounts 
			SET password = ? 
			WHERE email = ?
		''', (self.hash_password(new_password), email))
		
		rows_affected = cursor.rowcount
		conn.commit()
		conn.close()

		return rows_affected > 0
	
	def update_account(self, account_id, name, DOB, contact_number, email, password, gender, travel_level, bucket_list, bio, profile_picture):
		"""Update an existing account in the database by account_id"""
		email = email.lower()
		conn = sqlite3.connect(self.db_name)
		cursor = conn.cursor()
		cursor.execute("PRAGMA foreign_keys = ON")

		if isinstance(DOB, str):
			for format in ('%Y-%m-%d', '%a, %d %b %Y %H:%M:%S %Z', '%a, %d %b %Y %H:%M:%S GMT'):
				try:
					dob_date = datetime.strptime(DOB, format).date()
					break
				except ValueError:
					continue
			else:
				raise ValueError(f"Date format not recognized: {DOB}")
		else:
			dob_date = DOB
		
		today = date.today()
		age = today.year - dob_date.year - ((today.month, today.day) < (dob_date.month, dob_date.day))
		
		cursor.execute('SELECT role FROM accounts WHERE account_id = ?', (account_id,))
		current_role_result = cursor.fetchone()
		if current_role_result:
			current_role = current_role_result[0]
		else:
			current_role = 'youth'

		if current_role != 'admin':
			if age >= 60:
				new_role = 'senior'
			else:
				new_role = 'youth'
		else:
			new_role = current_role

		DOB = dob_date.strftime('%Y-%m-%d')

		new_password = password
		if '$' not in password:
			new_password = self.hash_password(password)

		cursor.execute('''
			UPDATE accounts 
			SET name = ?, DOB = ?, contact_number = ?, email = ?, password = ?, gender = ?, travel_level = ?, bucket_list = ?, bio = ?, profile_picture = ?, role = ?
			WHERE account_id = ?
		''', (name, DOB, contact_number, email, new_password, gender, travel_level, bucket_list, bio, profile_picture, new_role, account_id))
		
		rows_affected = cursor.rowcount
		conn.commit()
		conn.close()
		
		return rows_affected > 0
	
	def update_account_role(self, account_id, new_role):
		"""Update the role for an existing account by account ID (admin only)"""
		conn = sqlite3.connect(self.db_name)
		cursor = conn.cursor()

		if new_role in ['admin', 'senior', 'youth']:
			cursor.execute('''
				UPDATE accounts 
				SET role = ?
				WHERE account_id = ?
			''', (new_role, account_id))
		
		rows_affected = cursor.rowcount
		conn.commit()
		conn.close()
		
		return rows_affected > 0

	def delete_account(self, account_id):
		"""Delete a user from the database using their account_id"""
		conn = sqlite3.connect(self.db_name)
		cursor = conn.cursor()
		cursor.execute("PRAGMA foreign_keys = ON")
		
		cursor.execute('''
			DELETE FROM accounts WHERE account_id = ?
		''', (account_id,))
		
		rows_affected = cursor.rowcount
		conn.commit()
		conn.close()

		return rows_affected > 0

	def insert_support_request(self, name, email, problem):
		"""Insert a new request into the database"""
		email = email.lower()
		conn = sqlite3.connect(self.db_name)
		cursor = conn.cursor()

		cursor.execute('''
			INSERT INTO support_requests (name, email, problem)
			VALUES (?, ?, ?)
		''', (name, email, problem))

		request_id = cursor.lastrowid
		conn.commit()
		conn.close()

		return request_id
	
	def get_support_request_by_id(self, request_id):
		"""Retrieve a specific request by request_id"""
		conn = sqlite3.connect(self.db_name)
		cursor = conn.cursor()

		cursor.execute('''
			SELECT * FROM support_requests WHERE request_id = ?
		''', (request_id,))

		request_data = cursor.fetchone()
		conn.close()

		return request_data

	def get_all_support_request(self):
		"""Retrieve all requests by request_id"""
		conn = sqlite3.connect(self.db_name)
		cursor = conn.cursor()

		cursor.execute('''
			SELECT * FROM support_requests ORDER BY request_id
		''')

		request_data = cursor.fetchall()
		conn.close()

		return request_data
	
	def update_support_request_status(self, request_id, new_status):
		"""Update request status"""
		conn = sqlite3.connect(self.db_name)
		cursor = conn.cursor()

		cursor.execute('''
			UPDATE support_requests
			SET status = ?
			WHERE request_id = ?
		''', (new_status, request_id))

		rows_affected = cursor.rowcount
		conn.commit()
		conn.close()
		
		return rows_affected > 0

	def insert_group(self, owner_id, group_name, travel_type, max_participants, description=None):
		"""Insert a new group into the groups table"""
		# John's message group function
		msgGrp = self.createMessageGroup(group_name)

		conn = sqlite3.connect(self.db_name)
		cursor = conn.cursor()
		cursor.execute("PRAGMA foreign_keys = ON")

		cursor.execute('''
			INSERT INTO groups (owner_id, group_name, travel_type, max_participants, description, message_group_id)
			VALUES (?, ?, ?, ?, ?, ?)
		''', (owner_id, group_name, travel_type, max_participants, description, msgGrp))

		group_id = cursor.lastrowid
		conn.commit()
		conn.close()

		return group_id
	
	def update_group(self, group_id, group_name, travel_type, max_participants, description):
		"""Update an existing group in the database"""
		conn = sqlite3.connect(self.db_name)
		cursor = conn.cursor()
		cursor.execute("PRAGMA foreign_keys = ON")

		cursor.execute('''
			UPDATE groups
			SET group_name = ?, travel_type = ?, max_participants = ?, description = ?
			WHERE group_id = ?
		''', (group_name, travel_type, max_participants, description, group_id))

		rows_affected = cursor.rowcount
		conn.commit()
		conn.close()
		
		return rows_affected > 0
	
	def update_group_owner(self, group_id, new_owner_id):
		"""Update the owner of a group (admin only)"""
		conn = sqlite3.connect(self.db_name)
		cursor = conn.cursor()
		cursor.execute("PRAGMA foreign_keys = ON")
		
		cursor.execute('''
			UPDATE groups 
			SET owner_id = ?
			WHERE group_id = ?
		''', (new_owner_id, group_id))
		
		rows_affected = cursor.rowcount
		conn.commit()
		conn.close()
		
		return rows_affected > 0
	
	def delete_group(self, group_id):
		"""Delete a group from the database using group_id"""
		conn = sqlite3.connect(self.db_name)
		cursor = conn.cursor()
		cursor.execute("PRAGMA foreign_keys = ON")

		cursor.execute('''
			DELETE FROM account_groups WHERE group_id = ?
		''', (group_id,))
	
		cursor.execute('''
			DELETE FROM groups WHERE group_id = ?
		''', (group_id,))

		rows_affected = cursor.rowcount
		conn.commit()
		conn.close()

		return rows_affected > 0
	
	def insert_account_group(self, account_id, group_id):
		"""Insert account into a group (join group)"""
		conn = sqlite3.connect(self.db_name)
		cursor = conn.cursor()
		cursor.execute("PRAGMA foreign_keys = ON")

		cursor.execute('''
			SELECT COUNT(*) FROM account_groups WHERE group_id = ?
		''', (group_id,))
		current_count = cursor.fetchone()[0]

		cursor.execute('''
			SELECT max_participants FROM groups WHERE group_id = ?
		''', (group_id,))
		max_participants = cursor.fetchone()[0]

		if current_count >= max_participants:
			conn.close()
			return False

		# John's message group function
		cursor.execute('''
			SELECT message_group_id FROM groups WHERE group_id = ?
		''', (group_id,))
		message_group_id = cursor.fetchone()[0]


		cursor.execute('''
			INSERT OR IGNORE INTO account_groups (account_id, group_id)
			VALUES (?, ?)
		''', (account_id, group_id))

		conn.commit()

		# John's message group function
		self.addMemberMessageGroup(message_group_id, account_id)
		self.sendMessage(
			message_group_id, -1, 
			"New member(s) were added to the group."
		)

		conn.close()

		return cursor.rowcount > 0
	
	def delete_account_group(self, account_id, group_id):
		"""Remove an account from a group (leave group)"""
		conn = sqlite3.connect(self.db_name)
		cursor = conn.cursor()
		cursor.execute("PRAGMA foreign_keys = ON")

		# John's message group function
		cursor.execute('''
			SELECT message_group_id FROM groups WHERE group_id = ?
		''', (group_id,))
		message_group_id = cursor.fetchone()[0]


		cursor.execute('''
			DELETE FROM account_groups
			WHERE account_id = ? AND group_id = ?
		''', (account_id, group_id))

		rows_affected = cursor.rowcount
		conn.commit()

		# John's message group function
		self.removeMemberMessageGroup(message_group_id, accId=account_id)

		conn.close()

		return rows_affected > 0

	def get_groups_by_account(self, account_id):
		"""Retrieve all groups that the account has joined"""
		conn = sqlite3.connect(self.db_name)
		cursor = conn.cursor()
		cursor.execute("PRAGMA foreign_keys = ON")

		cursor.execute('''
			SELECT g.group_id, g.owner_id, g.group_name, g.travel_type, g.max_participants, g.description, COUNT(ag2.account_id) AS participants_count
			FROM groups g
			JOIN account_groups ag 
			ON g.group_id = ag.group_id
			LEFT OUTER JOIN account_groups ag2 
			ON g.group_id = ag2.group_id
			WHERE ag.account_id = ?
			GROUP BY g.group_id
		''', (account_id,))

		groups_data = cursor.fetchall()
		conn.close()

		return groups_data

	def get_groups_not_joined_by_account(self, account_id):
		"""Retrieve all groups that the account not in"""
		conn = sqlite3.connect(self.db_name)
		cursor = conn.cursor()
		cursor.execute("PRAGMA foreign_keys = ON")

		cursor.execute('''
			SELECT g.group_id, g.owner_id, g.group_name, g.travel_type, g.max_participants, g.description, COUNT(ag.account_id) AS participants_count
			FROM groups g
			LEFT OUTER JOIN account_groups ag 
			ON g.group_id = ag.group_id
			WHERE g.group_id NOT IN (
				SELECT group_id FROM account_groups WHERE account_id = ?
			)
			GROUP BY g.group_id
		''', (account_id,))

		groups_data = cursor.fetchall()
		conn.close()

		return groups_data

	def get_group_by_name(self, group_name):
		"""Retrieve a specific group by name"""
		conn = sqlite3.connect(self.db_name)
		cursor = conn.cursor()

		cursor.execute('''
			SELECT * FROM groups WHERE group_name = ?
		''', (group_name,))
		group_data = cursor.fetchone()

		conn.close()
		return group_data
	
	def get_group_by_id(self, group_id):
		"""Retrieve a specific group by id""" 
		conn = sqlite3.connect(self.db_name) 
		cursor = conn.cursor() 
		
		cursor.execute('''
			SELECT g.group_id, g.owner_id, g.group_name, g.travel_type, g.max_participants, g.description, COUNT(ag.account_id) as participants_count
			FROM groups g
			LEFT OUTER JOIN account_groups ag 
			ON g.group_id = ag.group_id
			WHERE g.group_id = ?
			GROUP BY g.group_id
		''', (group_id,))
		group_data = cursor.fetchone()
		
		conn.close() 
		return group_data
	
	def get_group_participants(self, group_id):
		"""Return list of participant's IDs in a specific group"""
		conn = sqlite3.connect(self.db_name)
		cursor = conn.cursor()

		cursor.execute('''
			SELECT a.account_id
			FROM accounts a
			JOIN account_groups ag 
			ON a.account_id = ag.account_id
			WHERE ag.group_id = ?
		''', (group_id,))
		ids = cursor.fetchall()
		conn.close()

		return [id[0] for id in ids]
	
	def get_all_groups(self):
		"""Retrievea all groups"""
		conn = sqlite3.connect(self.db_name)
		cursor = conn.cursor()

		cursor.execute('''
			SELECT g.group_id, g.owner_id, g.group_name, g.travel_type, g.max_participants, g.description, COUNT(ag.account_id) AS participants_count
			FROM groups g
			LEFT OUTER JOIN account_groups ag 
			ON g.group_id = ag.group_id
			GROUP BY g.group_id
			ORDER BY g.group_id
		''')
		
		groups_data = cursor.fetchall()
		conn.close()

		return groups_data
	
	def search_users_for_group_invite(self, username, group_id, requester_id):
		"""Retrieve all users by username, excludes current group members and group owner"""
		conn = sqlite3.connect(self.db_name)
		cursor = conn.cursor()
		
		cursor.execute("""
			SELECT a.account_id, a.name, a.profile_picture
			FROM accounts a
			WHERE a.name LIKE ?
			AND a.account_id != ?
			AND a.account_id NOT IN (
				SELECT account_id 
				FROM account_groups 
				WHERE group_id = ?
			)
		""", (f"%{username}%", requester_id, group_id))
		
		users = cursor.fetchall()
		conn.close()

		return users
	
	def has_pending_group_invite(self, user_id, group_id):
		"""Check if user already has a pending invite notification for this group"""
		conn = sqlite3.connect(self.db_name)
		cursor = conn.cursor()
		
		cursor.execute("""
			SELECT COUNT(*)
			FROM notifications
			WHERE for_user_id = ?
			AND has_seen_flag = 0
			AND message LIKE ?
		""", (user_id, f'%/group/{group_id}/join%'))
		
		count = cursor.fetchone()[0]
		conn.close()
		
		return count > 0

	def create_group_invite_notification(self, inviter_id, invitee_id, group_id):
		"""Create notification for group invite"""
		if self.has_pending_group_invite(invitee_id, group_id):
			return False

		conn = sqlite3.connect(self.db_name)
		cursor = conn.cursor()

		inviter_name = self.getNameOfAccountId(inviter_id)
		cursor.execute("""
			SELECT group_name 
			FROM groups 
			WHERE group_id = ? 
			LIMIT 1
		""", (group_id,))

		result = cursor.fetchone()
		if not result:
			conn.close()
			return False
		group_name = result[0]
		conn.close()
		
		group_link = DatabaseHelper.safeLink(f"/group/{group_id}/join", "Join here")
		content = f"<b>{inviter_name}</b> has invited you to join their group <b>{DatabaseHelper.esc(group_name)}</b>! {group_link}"
		
		self.createNotification(invitee_id, content)
		return True



	# John's database functions
	def getAccountRole(self, id: int) -> str:
		conn: sqlite3.Connection = sqlite3.connect(self.db_name)
		cursor: sqlite3.Cursor = conn.cursor()

		_=cursor.execute("""
			SELECT role
			FROM accounts
			WHERE account_id == ?
			LIMIT 1""", 
			(id,)
		)
		
		data: tuple[str]|None = typing.cast(tuple[str]|None, cursor.fetchone())
		conn.close()

		if (data is None):
			return "Deleted"
		role: str = data[0]
		return role


	def isUserExists(self, id: int) -> bool:
		conn: sqlite3.Connection = sqlite3.connect(self.db_name)
		cursor: sqlite3.Cursor = conn.cursor()

		_=cursor.execute("SELECT EXISTS(SELECT 1 FROM accounts WHERE account_id = ?);",
			(id,)
		)
		exists: bool = typing.cast(bool, cursor.fetchone()[0])

		conn.close()
		return exists

	def getSubforums(self) -> dict[int, str]: # get list of forum names
		conn: sqlite3.Connection = sqlite3.connect(self.db_name)
		cursor: sqlite3.Cursor = conn.cursor()

		_=cursor.execute("SELECT forum_id, forum_name FROM subforum")

		data: dict[int, str] = {}
		for row in typing.cast(list[tuple[int, str]], cursor.fetchall()):
			data[row[0]] = row[1]

		conn.close()
		
		return data

	def getSubforumName(self, id: int) -> str:
		conn: sqlite3.Connection = sqlite3.connect(self.db_name)
		cursor: sqlite3.Cursor = conn.cursor()

		_=cursor.execute(
			"SELECT forum_name FROM subforum WHERE forum_id = ? LIMIT 1",
			(id,)
		)

		data: str = typing.cast(str, cursor.fetchone()[0])
		conn.close()
		
		return data


	def getThreadMetadata(self, id: int) -> tuple[int, str, str]:
		conn: sqlite3.Connection = sqlite3.connect(self.db_name)
		cursor: sqlite3.Cursor = conn.cursor()
		
		_=cursor.execute(
			"SELECT forum_id, title FROM threads WHERE thread_id = ? LIMIT 1",
			(id,)
		)
		data: tuple[int, str] = typing.cast(tuple[int, str], cursor.fetchone())
		forumId: int = data[0]
		title: str = data[1]

		_=cursor.execute("""
			SELECT forum_name FROM subforum WHERE forum_id = ? LIMIT 1
		""", (forumId, ))

		forumName: str = typing.cast(str, cursor.fetchone()[0])
		conn.close()
		
		return (forumId, forumName, title)

	
	def createThread(
		self, forumId: int, authorId: int, title: str, content: str, shouldPin: bool
	) -> int | None:
		conn: sqlite3.Connection = sqlite3.connect(self.db_name)
		cursor: sqlite3.Cursor = conn.cursor()
		
		# Insert thread
		_=cursor.execute("""
			INSERT INTO threads (forum_id, title, author_id, pinned_status)
			VALUES (?, ?, ?, ?)
		""", (forumId, title, authorId, shouldPin)
		)
		
		# Get the ID of the newly created thread
		threadId: int | None = cursor.lastrowid
		if (threadId is None):
			conn.close()
			return None
		
		# Insert the first post
		_=cursor.execute("""
			INSERT INTO posts (thread_id, author_id, content)
			VALUES (?, ?, ?)
		""", (threadId, authorId, content))
		
		conn.commit()
		conn.close()

		return threadId

	@staticmethod
	def amendThreadModificationTime(cursor: sqlite3.Cursor, threadId: int) -> None:
		_=cursor.execute("""
			UPDATE threads
			SET modification_time = CURRENT_TIMESTAMP
			WHERE thread_id = ?
		""", (threadId, ))

	def getNameOfAccountId(self, accountId: int) -> str:
		conn: sqlite3.Connection = sqlite3.connect(self.db_name)
		cursor: sqlite3.Cursor = conn.cursor()

		_=cursor.execute(
			"SELECT name FROM accounts WHERE account_id = ? LIMIT 1",
			(accountId,)
		)

		accountName: str = ''
		try:
			accountName = typing.cast(str, cursor.fetchone()[0])
		except TypeError:
			accountName = f"Deleted User {accountId}"

		conn.close()
		return accountName

	def getAvatar(self, accountId: int) -> str:
		conn: sqlite3.Connection = sqlite3.connect(self.db_name)
		cursor: sqlite3.Cursor = conn.cursor()

		_=cursor.execute(
			"SELECT profile_picture FROM accounts WHERE account_id = ? LIMIT 1",
			(accountId,)
		)

		avatar: str = ''
		try:
			avatar = typing.cast(str, cursor.fetchone()[0])
		except TypeError:
			avatar = "../default_avatar.png"

		conn.close()
		return avatar

	def getThreadLastReplyInfo(self, threadId: int) -> tuple[str, str]:
		conn: sqlite3.Connection = sqlite3.connect(self.db_name)
		cursor: sqlite3.Cursor = conn.cursor()
		
		_=cursor.execute(
			"""
			SELECT 
				author_id, creation_time
			FROM posts
			WHERE thread_id = ?
			ORDER BY creation_time DESC
			LIMIT 1
			""", 
			(threadId,)
		)
		data: tuple[int, str] = typing.cast(tuple[int, str], cursor.fetchone())
		lastReplyAuthorId: int = data[0]
		replyInfo: tuple[str, str] =  (
			self.getNameOfAccountId(lastReplyAuthorId), 
			data[1]
		)
		conn.close()

		return replyInfo

	def getThreadAuthor(self, threadId: int) -> int:
		conn: sqlite3.Connection = sqlite3.connect(self.db_name)
		cursor: sqlite3.Cursor = conn.cursor()

		_=cursor.execute(
			"SELECT author_id FROM threads WHERE thread_id = ? LIMIT 1", 
			(threadId,)
		)

		authorId: int = typing.cast(int, cursor.fetchone()[0])
		conn.close()
		return authorId

	def incrementThreadView(self, threadId: int) -> None:
		conn: sqlite3.Connection = sqlite3.connect(self.db_name)
		cursor: sqlite3.Cursor = conn.cursor()

		_=cursor.execute(
			"UPDATE threads SET views = views + 1 WHERE thread_id = ?",
			(threadId,)
		)

		conn.commit()
		conn.close()

	def addReplyToThread(self, threadId: int, authorId: int, content: str) -> None:
		conn: sqlite3.Connection = sqlite3.connect(self.db_name)
		cursor: sqlite3.Cursor = conn.cursor()

		_=cursor.execute("""
			INSERT INTO posts (thread_id, author_id, content)
			VALUES (?, ?, ?)
		""", (threadId, authorId, content))

		DatabaseHelper.amendThreadModificationTime(cursor, threadId)
		
		conn.commit()
		conn.close()

	def editThreadPost(self, postId: int, threadId: int, content: str) -> None:
		conn: sqlite3.Connection = sqlite3.connect(self.db_name)
		cursor: sqlite3.Cursor = conn.cursor()

		_=cursor.execute(
			"UPDATE posts SET content = ? WHERE post_id = ?",
			(content, postId)
		)

		DatabaseHelper.amendThreadModificationTime(cursor, threadId)
		
		conn.commit()
		conn.close()

	def deleteThreadPost(self, postId: int, threadId: int) -> None:
		conn: sqlite3.Connection = sqlite3.connect(self.db_name)
		cursor: sqlite3.Cursor = conn.cursor()

		_=cursor.execute("DELETE FROM posts WHERE post_id = ?", (postId,))

		DatabaseHelper.amendThreadModificationTime(cursor, threadId)
		
		conn.commit()
		conn.close()

	def getAuthorInfoForum(self, accId: int) -> tuple[str, int, int, str]:
		conn: sqlite3.Connection = sqlite3.connect(self.db_name)
		cursor: sqlite3.Cursor = conn.cursor()

		_=cursor.execute("""
				SELECT account_creation, reputation, bio
				FROM accounts 
				WHERE account_id = ?
			""",
			(accId,)
		)

		data: tuple[str, int, str]|None = typing.cast(
			tuple[str, int, str]|None, cursor.fetchone()
		)
		if (data is None):
			conn.close()
			return ("1970-01-01 00:00:00", 0, 0, '')

		joinDate: str = data[0]
		repCount: int = data[1]
		biography: str = data[2]

		_=cursor.execute(
			"SELECT COUNT(post_id) FROM posts WHERE author_id = ?", (accId,)
		)
		postCount: int = typing.cast(int, cursor.fetchone()[0])

		conn.close()
		return (joinDate, postCount, repCount, biography)

	def getPostThread(self, postId: int) -> int:
		conn: sqlite3.Connection = sqlite3.connect(self.db_name)
		cursor: sqlite3.Cursor = conn.cursor()

		_=cursor.execute(
			"SELECT thread_id FROM posts WHERE post_id = ? LIMIT 1", 
			(postId,)
		)

		threadId: int = typing.cast(int, cursor.fetchone()[0])
		conn.close()
		return threadId

	def getPostAuthor(self, postId: int) -> int:
		conn: sqlite3.Connection = sqlite3.connect(self.db_name)
		cursor: sqlite3.Cursor = conn.cursor()

		_=cursor.execute(
			"SELECT author_id FROM posts WHERE post_id = ? LIMIT 1", 
			(postId,)
		)

		authorId: int = typing.cast(int, cursor.fetchone()[0])
		conn.close()
		return authorId

	def getCountThreadReplies(self, threadId: int) -> int:
		conn: sqlite3.Connection = sqlite3.connect(self.db_name)
		cursor: sqlite3.Cursor = conn.cursor()

		_=cursor.execute(
			"""
			SELECT 
				COUNT(post_id)
			FROM posts
			WHERE thread_id = ?
			""", 
			(threadId,)
		)

		count: int = typing.cast(int, cursor.fetchone()[0])
		conn.close()
		return count

	def getForumPostCount(self, forumId: int) -> int:
		conn: sqlite3.Connection = sqlite3.connect(self.db_name)
		cursor: sqlite3.Cursor = conn.cursor()

		_=cursor.execute(
			"""
			SELECT COUNT(posts.post_id)
			FROM posts
			JOIN threads ON posts.thread_id = threads.thread_id
			WHERE threads.forum_id = ?
			""", 
			(forumId,)
		)

		count: int = typing.cast(int, cursor.fetchone()[0])
		conn.close()
		return count

	def getForumThreadCount(self, forumId: int) -> int:
		conn: sqlite3.Connection = sqlite3.connect(self.db_name)
		cursor: sqlite3.Cursor = conn.cursor()

		_=cursor.execute(
			"""
			SELECT COUNT(thread_id)
			FROM threads
			WHERE forum_id = ?
			""", 
			(forumId,)
		)

		count: int = typing.cast(int, cursor.fetchone()[0])
		conn.close()
		return count

	
	def getThreadPosts(self, threadId: int) \
	-> list[tuple[int, int, str, int, int, int, str]]:
		conn: sqlite3.Connection = sqlite3.connect(self.db_name)
		cursor: sqlite3.Cursor = conn.cursor()
		
		_=cursor.execute(
			"""
			SELECT 
				post_id, author_id, content, react_like, 
				react_heart, react_smile, creation_time
			FROM posts
			WHERE thread_id = ?
			""", 
			(threadId,)
		)

		posts: list[tuple[int, int, str, int, int, int, str]] =  typing.cast(
			list[tuple[int, int, str, int, int, int, str]], cursor.fetchall()
		)
		conn.close()
		return posts

	def getSubforumNormalThreads(self, forumId: int) \
	-> list[tuple[int, str, int, str, int]]: 
		# NOTE: this only gets non-pinned posts, use `getSubforumPinnedThreads` 
		# to get a list of post IDs that are pinned.
		# By default, the results should be descending by `modification_time`
		conn: sqlite3.Connection = sqlite3.connect(self.db_name)
		cursor: sqlite3.Cursor = conn.cursor()
		
		_=cursor.execute(
			"""
			SELECT 
				thread_id,
				title,
				author_id,
				creation_time,
				views
			FROM threads
			WHERE forum_id = ? AND NOT(pinned_status)
			ORDER BY modification_time DESC
			""", 
			(forumId,)
		)

		threads: list[tuple[int, str, int, str, int]] =  typing.cast(
			list[tuple[int, str, int, str, int]],
			cursor.fetchall()
		)
		conn.close()
		return threads


	def getSubforumPinnedThreads(self, forumId: int) \
	-> list[tuple[int, str, int, str, int]]:
		conn: sqlite3.Connection = sqlite3.connect(self.db_name)
		cursor: sqlite3.Cursor = conn.cursor()
		
		_=cursor.execute(
			"""
			SELECT 
				thread_id,
				title,
				author_id,
				creation_time,
				views
			FROM threads
			WHERE forum_id = ? AND pinned_status
			""", 
			(forumId,)
		)

		threads: list[tuple[int, str, int, str, int]] =  typing.cast(
			list[tuple[int, str, int, str, int]],
			cursor.fetchall()
		)
		conn.close()
		return threads

	def getUserReactionToPost(self, postId: int, reactorId: int) -> str | None:
		conn: Connection = sqlite3.connect(self.db_name)
		cursor: Cursor = conn.cursor()

		_ = cursor.execute(
			"""
			SELECT reaction_type
			FROM post_reactions
			WHERE post_id = ? AND reactor_id = ?
			""",
			(postId, reactorId)
		)

		row: tuple[str | None] | None = typing.cast(
			tuple[str|None]|None, cursor.fetchone()
		)
		conn.close()

		if (not row):
			return None
		return typing.cast(str, row[0])  # 'like' | 'heart' | 'smile'

	def reactToPost(self, postId: int, reactorId: int, reactionType: str) -> None:
		if reactionType not in ("like", "heart", "smile"): return

		conn: Connection = sqlite3.connect(self.db_name)
		cursor: Cursor = conn.cursor()

		# Who owns the post?
		postAuthorId = self.getPostAuthor(postId)

		if postAuthorId == reactorId:
			conn.close()
			return

		_=cursor.execute(
			"""
				SELECT reaction_type 
				FROM post_reactions 
				WHERE post_id = ? AND reactor_id = ? 
				LIMIT 1
			""",
			(postId, reactorId)
		)
		existing: tuple[str] = typing.cast(tuple[str], cursor.fetchone())
		existingType: str | None = existing[0] if existing else None

		def inc(col: str, amount: int):
			_=cursor.execute(
				f"UPDATE posts SET {col} = {col} + ? WHERE post_id = ?", 
				(amount, postId)
			)

		def rep(amount: int):
			_=cursor.execute(
				"UPDATE accounts SET reputation = reputation + ? WHERE account_id = ?", 
				(amount, postAuthorId)
			)

		# remove reaction if its the same
		if existingType == reactionType:
			_=cursor.execute(
				"DELETE FROM post_reactions WHERE post_id = ? AND reactor_id = ?",
				(postId, reactorId)
			)
			if reactionType == "like":
				inc("react_like", -1)
			elif reactionType == "heart":
				inc("react_heart", -1)
			else:
				inc("react_smile", -1)

			rep(-1)

		# If different reaction exists -> switch
		elif existingType is not None:
			# decrement old
			if existingType == "like":
				inc("react_like", -1)
			elif existingType == "heart":
				inc("react_heart", -1)
			else:
				inc("react_smile", -1)

			# update to new
			_=cursor.execute(
				"""
					UPDATE post_reactions
					SET reaction_type = ?
					WHERE post_id = ? AND reactor_id = ?
				""",
				(reactionType, postId, reactorId)
			)

			if reactionType == "like":
				inc("react_like", 1)
			elif reactionType == "heart":
				inc("react_heart", 1)
			else:
				inc("react_smile", 1)
		else:
			_=cursor.execute(
				"""INSERT INTO post_reactions (post_id, reactor_id, reaction_type) 
				VALUES (?, ?, ?)""",
				(postId, reactorId, reactionType)
			)

			if reactionType == "like":
				inc("react_like", 1)
			elif reactionType == "heart":
				inc("react_heart", 1)
			else:
				inc("react_smile", 1)

			conn.commit()
			self.createNewPostReactNotif(
				postAuthorId, postId, reactorId, reactionType
			)

			rep(1)

		conn.commit()
		conn.close()

	@staticmethod
	def amendMessageGroupModificationTime(cursor: sqlite3.Cursor, id: int):
		_=cursor.execute("""
			UPDATE message_groups
			SET modification_time = CURRENT_TIMESTAMP
			WHERE group_id = ?
		""", (id, ))

	def createMessageGroup(self, groupName: str) -> int | None:
		conn: Connection = sqlite3.connect(self.db_name)
		cursor: Cursor = conn.cursor()

		_=cursor.execute(
			"INSERT INTO message_groups (group_name) VALUES (?)", (groupName,)
		)

		# Get the ID of the newly created thread
		groupId: int | None = cursor.lastrowid

		conn.commit()
		conn.close()

		if (groupId is None):
			return None
		return groupId

	def getMessageGroupMembers(self, groupId: int) -> list[int]:
		conn: Connection = sqlite3.connect(self.db_name)
		cursor: Cursor = conn.cursor()

		_=cursor.execute(
			"SELECT account_id FROM message_group_members WHERE group_id = ?",
			(groupId,)
		)

		data: list[int] = [
			int(i[0]) for i in typing.cast(list[tuple[int]], cursor.fetchall())
		]

		conn.close()
		return data

	def getLastMessage(self, groupId: int) -> str:
		conn: Connection = sqlite3.connect(self.db_name)
		cursor: Cursor = conn.cursor()

		_=cursor.execute("""
			SELECT content
			FROM messages
			WHERE group_id = ?
			ORDER BY message_id DESC
			LIMIT 1
			""",
			(groupId,)
		)

		fetched: tuple[str]|None = typing.cast(tuple[str]|None, cursor.fetchone())
		data: str = ''
		if (fetched):
			data = fetched[0]
		conn.close()
		
		return data

	def getLastMessageGroupModificationTime(self, groupId: int) -> str:
		conn: Connection = sqlite3.connect(self.db_name)
		cursor: Cursor = conn.cursor()

		_=cursor.execute("""
			SELECT modification_time
			FROM message_groups
			WHERE group_id = ?
			LIMIT 1
			""",
			(groupId,)
		)

		data: str = typing.cast(str, cursor.fetchone()[0])
		conn.close()
		
		return data

	def removeMemberMessageGroup(self, groupId: int, accId: int) -> None:
		conn: Connection = sqlite3.connect(self.db_name)
		cursor: Cursor = conn.cursor()

		_=cursor.execute(
			"""
			DELETE FROM message_group_members
			WHERE group_id = ? AND account_id = ?
			""",
			(groupId, accId)
		)

		conn.commit()
		conn.close()

	def addMemberMessageGroup(self, groupId: int, accId: int) -> None:
		conn: Connection = sqlite3.connect(self.db_name)
		cursor: Cursor = conn.cursor()

		_=cursor.execute(
			"""
			INSERT OR IGNORE INTO message_group_members (group_id, account_id)
			VALUES (?, ?)
			""",
			(groupId, accId)
		)

		conn.commit()
		conn.close()

	def getMessageGroupsOfUser(self, accId: int) -> list[int]:
		conn: Connection = sqlite3.connect(self.db_name)
		cursor: Cursor = conn.cursor()

		_=cursor.execute("""
			SELECT mg.group_id
			FROM message_group_members m
			JOIN message_groups mg ON mg.group_id = m.group_id
			WHERE m.account_id = ?
			ORDER BY mg.modification_time DESC
			""",
			(accId,)
		)

		data: list[tuple[int]] = typing.cast(list[tuple[int]], cursor.fetchall())
		conn.close()
		
		groups: list[int] = [i[0] for i in data]
		return groups

	def getMessageGroupName(self, groupId: int) -> str:
		conn: Connection = sqlite3.connect(self.db_name)
		cursor: Cursor = conn.cursor()

		_=cursor.execute("""
			SELECT group_name
			FROM message_groups
			WHERE group_id = ?
			LIMIT 1
			""",
			(groupId,)
		)

		data: str = typing.cast(str, cursor.fetchone()[0])
		conn.close()
		
		return data

	def getAutoGeneratedMessageGroupPicture(self, groupId: int, userId: int) -> str:
		conn: Connection = sqlite3.connect(self.db_name)
		cursor: Cursor = conn.cursor()

		_=cursor.execute("""
			SELECT mgm.account_id, COUNT(m.message_id) AS message_count
			FROM message_group_members AS mgm
			LEFT JOIN messages AS m
			ON m.group_id = mgm.group_id AND m.account_id = mgm.account_id
			WHERE mgm.group_id = ? AND mgm.account_id <> ?
			GROUP BY mgm.account_id
			ORDER BY message_count DESC
			LIMIT 1
			""",
			(groupId, userId)
		)

		data: tuple[int] | None = typing.cast(tuple[int] | None, cursor.fetchone())
		if (data is None): 
			conn.close()
			return "../default_avatar.png"

		conn.close()
		accId: int =  data[0]
		
		return self.getAvatar(accId)

	def getMessages(self, groupId: int) -> list[tuple[int, str]]:
		conn: Connection = sqlite3.connect(self.db_name)
		cursor: Cursor = conn.cursor()

		_=cursor.execute("""
			SELECT account_id, content
			FROM messages
			WHERE group_id = ?
			""",
			(groupId,)
		)

		data: list[tuple[int, str]] = typing.cast(
			list[tuple[int, str]], cursor.fetchall()
		)

		conn.close()

		return data

	def isUserMemberofMessageGroup(self, groupId: int, accId: int) -> bool:
		conn: Connection = sqlite3.connect(self.db_name)
		cursor: Cursor = conn.cursor()
		_=cursor.execute("""
			SELECT EXISTS(
				SELECT 1
				FROM message_group_members
				WHERE group_id = ? AND account_id = ?
				LIMIT 1
			)""",
			(groupId, accId)
		)

		isMember: bool = typing.cast(bool, cursor.fetchone()[0])

		conn.close()
		return isMember
		
	def sendMessage(self, groupId: int, accId: int, content: str) -> None:
		conn: Connection = sqlite3.connect(self.db_name)
		cursor: Cursor = conn.cursor()

		_=cursor.execute(
			"""
			INSERT INTO messages (group_id, account_id, content)
			VALUES (?, ?, ?)
			""",
			(groupId, accId, content)
		)

		DatabaseHelper.amendMessageGroupModificationTime(cursor, groupId)

		conn.commit()
		conn.close()

	def getPossibleAccountIdsFromUsername(self, username: str, avoidId: int = -1)\
	-> list[tuple[int, str]]:
		conn: Connection = sqlite3.connect(self.db_name)
		cursor: Cursor = conn.cursor()

		usernameEscaped: str = username.replace('%', "\\%")

		_=cursor.execute("""
			SELECT account_id, name
			FROM accounts 
			WHERE name LIKE ? AND account_id <> ?
			""", 
			(f"%{usernameEscaped}%", avoidId)
		)
		data: list[tuple[int, str]] = typing.cast(
			list[tuple[int, str]], cursor.fetchall()
		)
		conn.close()
		
		return data

	def updateLastOnline(self, accId: int) -> None:
		conn: Connection = sqlite3.connect(self.db_name)
		cursor: Cursor = conn.cursor()

		_=cursor.execute("""
			UPDATE accounts
			SET last_online = CURRENT_TIMESTAMP
			WHERE account_id = ?""",
			(accId,)
		)

		conn.commit()
		conn.close()

	def getOnlineUsers(self, minutes: int = 3) -> list[tuple[int, str]]:
		conn: Connection = sqlite3.connect(self.db_name)
		cursor: Cursor = conn.cursor()

		_=cursor.execute("""
			SELECT account_id, name
			FROM accounts
			WHERE last_online IS NOT NULL
			AND last_online >= datetime('now', ?)
			ORDER BY last_online DESC""",
			(f"-{minutes} minutes",)
		)

		data: list[tuple[int, str]] = typing.cast(
			list[tuple[int, str]], cursor.fetchall()
		)
		conn.close()
		return data

	def isUserOnline(self, accId: int, minutes: int = 3) -> bool:
		conn: Connection = sqlite3.connect(self.db_name)
		cursor: Cursor = conn.cursor()

		_=cursor.execute("""
			SELECT EXISTS(
				SELECT 1
				FROM accounts
				WHERE account_id = ?
				AND last_online IS NOT NULL
				AND last_online >= datetime('now', ?)
			)
			""",
			(accId, f"-{minutes} minutes")
		)

		isOnline: bool = bool(typing.cast(
			list[tuple[bool]], cursor.fetchone()[0])
		)
		conn.close()
		return isOnline

	def getLatestContent(self) -> list[tuple[int, int, int, str, str]]:
		conn: Connection = sqlite3.connect(self.db_name)
		cursor: Cursor = conn.cursor()

		_=cursor.execute("""
			SELECT forum_id, thread_id, author_id, title, creation_time
			FROM threads
			ORDER BY creation_time DESC
			LIMIT 3
		""")
		threadDatas: list[tuple[int, int, int, str, str]] = typing.cast(
			list[tuple[int,int,int,str,str]],
			cursor.fetchall()
		)

		conn.close()
		return threadDatas

	def getTrendingContent(self) -> list[tuple[int, int, int, str, str]]:
		conn: Connection = sqlite3.connect(self.db_name)
		cursor: Cursor = conn.cursor()

		_ = cursor.execute("""
			SELECT forum_id, thread_id, author_id, title, creation_time
			FROM threads
			ORDER BY
				(views * 1.0) / (
					(MAX(0.0, (julianday('now') - julianday(creation_time)) * 24.0) + 2.0)
				) DESC,
				views DESC,
				creation_time DESC
			LIMIT 3
		""")

		threadDatas: list[tuple[int, int, int, str, str]] = typing.cast(
			list[tuple[int, int, int, str, str]],
			cursor.fetchall()
		)

		conn.close()
		return threadDatas

	def createNotification(self, forUserId: int, messageHtml: str) -> None:
		conn: Connection = sqlite3.connect(self.db_name)
		cur: Cursor = conn.cursor()
		_=cur.execute("""
			INSERT INTO notifications (for_user_id, message)
			VALUES (?, ?)
		""", (forUserId, messageHtml))
		conn.commit()
		conn.close()

	def getUnreadNotificationCount(self, forUserId: int) -> int:
		conn: Connection = sqlite3.connect(self.db_name)
		cur: Cursor = conn.cursor()
		_=cur.execute("""
			SELECT COUNT(*)
			FROM notifications
			WHERE for_user_id = ? AND has_seen_flag = 0
		""", (forUserId,))
		count: int = int(typing.cast(tuple[int], cur.fetchone())[0])
		conn.close()
		return count

	def getNotifications(self, forUserId: int, limit: int = 20) \
	  -> list[tuple[int, str, int, str]]:
		"""
		Returns: [(notification_id, timestamp, has_seen_flag, message_html), ...]
		"""
		conn: Connection = sqlite3.connect(self.db_name)
		cur: Cursor = conn.cursor()
		_=cur.execute("""
			SELECT notification_id, timestamp, has_seen_flag, message
			FROM notifications
			WHERE for_user_id = ?
			ORDER BY datetime(timestamp) DESC
			LIMIT ?
		""", (forUserId, limit))
		rows: list[tuple[int, str, int, str]] = typing.cast(
			list[tuple[int, str, int, str]], cur.fetchall()
		)
		conn.close()
		return rows

	def markAllNotificationsSeen(self, forUserId: int) -> None:
		conn: Connection = sqlite3.connect(self.db_name)
		cur: Cursor = conn.cursor()
		_=cur.execute("""
			UPDATE notifications
			SET has_seen_flag = 1
			WHERE for_user_id = ? AND has_seen_flag = 0
		""", (forUserId,))
		conn.commit()
		conn.close()

	def getLatestNotificationId(self, forUserId: int) -> int:
		conn: Connection = sqlite3.connect(self.db_name)
		cur: Cursor = conn.cursor()
		_=cur.execute("""
			SELECT COALESCE(MAX(notification_id), 0)
			FROM notifications
			WHERE for_user_id = ?
		""", (forUserId,))
		val: int = int(typing.cast(tuple[int], cur.fetchone())[0])
		conn.close()
		return val

	@staticmethod
	def esc(s: str) -> str:
		return html.escape(s, quote=True)

	@staticmethod
	def safeLink(href: str, text: str) -> str:
		return f"<a href=\"{DatabaseHelper.esc(href)}\">{DatabaseHelper.esc(text)}</a>"

	def createNewThreadReplyNotif(self, replierId: int, threadId: int) -> None:
		forId: int = self.getThreadAuthor(threadId)
		if (replierId == forId): return

		threadTitle: str = self.getThreadMetadata(threadId)[2]
		replierName: str = self.getNameOfAccountId(replierId)
		
		replierLink: str = DatabaseHelper.safeLink(
			f"/user/{replierId}", replierName
		)
		threadLink: str = DatabaseHelper.safeLink(
			f"/thread/{threadId}",threadTitle
		)

		content: str = \
			f"{replierLink} has replied to your thread '{threadLink}'."

		self.createNotification(forId, content)

	def createNewPostReactNotif(
		self, forId: int, postId:int, reactorId: int, react: str
	) -> None:
		reactorName: str = self.getNameOfAccountId(reactorId)
		postThread: int = self.getPostThread(postId)

		reactorLink: str = DatabaseHelper.safeLink(
			f"/user/{reactorId}", reactorName
		)
		postLink: str = DatabaseHelper.safeLink(
			f"/thread/{postThread}#{postId}", "post"
		)

		content: str = \
			f"{reactorLink} reacted to your {postLink} with a {react}."

		self.createNotification(forId, content)

	def getStoryAuthor(self, storyId: int) -> int:
		conn: Connection = sqlite3.connect(self.db_name)
		cur: Cursor = conn.cursor()

		_=cur.execute("""
			SELECT account_id
			FROM stories
			WHERE story_id = ?
			LIMIT 1
		""", (storyId,))

		res: tuple[int] = typing.cast(tuple[int], cur.fetchone())
		conn.close()
		return res[-0]

	def createNewMemoryLikeNotif(
		self, storyId: int, likerId:int
	) -> None: 
		forId: int = self.getStoryAuthor(storyId)
		if (forId == likerId): return
		likerName: str = self.getNameOfAccountId(likerId)

		likerLink: str = DatabaseHelper.safeLink(
			f"/user/{likerId}", likerName
		)
		postLink: str = DatabaseHelper.safeLink(
			f"/feed", "memory"
		)

		content: str = \
			f"{likerLink} has liked your {postLink}."
		self.createNotification(forId, content)

	def createNewMemoryReplyNotif(self, storyId: int, replierId :int): 
		forId: int = self.getStoryAuthor(storyId)
		if (forId == replierId): return
		replierName: str = self.getNameOfAccountId(replierId)

		replierLink: str = DatabaseHelper.safeLink(
			f"/user/{replierId}", replierName
		)
		postLink: str = DatabaseHelper.safeLink(
			f"/feed", "memory"
		)

		content: str = \
			f"{replierLink} replied to your {postLink}."
		self.createNotification(forId, content)


	def ensureMessageActivitySeenRow(self, accId: int) -> None:
		conn: Connection = sqlite3.connect(self.db_name)
		cur: Cursor = conn.cursor()
		_=cur.execute("""
			INSERT OR IGNORE INTO message_activity_seen (account_id, last_seen_time)
			VALUES (?, CURRENT_TIMESTAMP)
		""", (accId,))
		conn.commit()
		conn.close()

	def markAllMessageActivitySeen(self, accId: int) -> None:
		conn: Connection = sqlite3.connect(self.db_name)
		cur: Cursor = conn.cursor()
		_=cur.execute("""
			INSERT OR IGNORE INTO message_activity_seen (account_id, last_seen_time)
			VALUES (?, CURRENT_TIMESTAMP)
		""", (accId,))
		# update to now
		_=cur.execute("""
			UPDATE message_activity_seen
			SET last_seen_time = CURRENT_TIMESTAMP
			WHERE account_id = ?
		""", (accId,))
		conn.commit()
		conn.close()

	def getLastSeenMessageActivityTime(self, accId: int) -> str:
		conn: Connection = sqlite3.connect(self.db_name)
		cur: Cursor = conn.cursor()
		_=cur.execute("""
			SELECT last_seen_time
			FROM message_activity_seen
			WHERE account_id = ?
		""", (accId,))
		row: tuple[str | None] = typing.cast(tuple[str|None], cur.fetchone())
		conn.close()
		return str(row[0]) if row else "1970-01-01 00:00:00"

	def getUnseenMessageActivityCount(self, accId: int) -> int:
		self.ensureMessageActivitySeenRow(accId)

		conn: Connection = sqlite3.connect(self.db_name)
		cur: Cursor = conn.cursor()

		_=cur.execute("""
			SELECT COUNT(*)
			FROM message_groups g
			JOIN message_group_members m ON m.group_id = g.group_id
			JOIN message_activity_seen s ON s.account_id = m.account_id
			WHERE m.account_id = ?
			AND datetime(g.modification_time) > datetime(s.last_seen_time)
		""", (accId,))
		count: int = typing.cast(tuple[int], cur.fetchone())[0]
		conn.close()
		return count

	def getLatestMessageActivityTimeForUser(self, accId: int) -> str:
		conn: Connection = sqlite3.connect(self.db_name)
		cur: Cursor = conn.cursor()
		_=cur.execute("""
			SELECT COALESCE(MAX(datetime(g.modification_time)), '1970-01-01 00:00:00')
			FROM message_groups g
			JOIN message_group_members m ON m.group_id = g.group_id
			WHERE m.account_id = ?
		""", (accId,))
		val: str = typing.cast(tuple[str], cur.fetchone())[0]
		conn.close()
		return val



	# Isaac's database functions
	def get_event_list(self):
		"""Return list of events for a specific group"""
		conn = sqlite3.connect(self.db_name)
		cursor = conn.cursor()

		cursor.execute('''
			SELECT *
			FROM event_list
		''',)
		event = cursor.fetchall()
		conn.close()

		return event
	
	def insert_event(self, event_name, description, criteria, location, start_date, end_date, group_id):
		"""Insert a new event into the events table"""
		conn = sqlite3.connect(self.db_name)
		cursor = conn.cursor()

		cursor.execute('''
			INSERT INTO event_list (event_name, description, criteria, location, start_date, end_date, group_id)
			VALUES (?, ?, ?, ?, ?, ?, ?)
		''', (event_name, description, criteria, location, start_date, end_date, group_id))


		conn.commit()
		conn.close()

		return cursor.rowcount > 0

	def get_event_by_id(self,event_id):
		"""Get data of a specific event"""
		conn = sqlite3.connect(self.db_name)
		cursor = conn.cursor()

		cursor.execute('''
		SELECT *
		FROM event_list
		WHERE event_id = ?''',(event_id,))

		event = cursor.fetchone()
		conn.close()

		return event
		
	def delete_event(self,event_id):
		"""Insert a new event into the events table"""
		conn = sqlite3.connect(self.db_name)
		cursor = conn.cursor()

		cursor.execute('''
			DELETE 
			FROM event_list
			WHERE event_id = ?
		''', (event_id,))


		conn.commit()
		conn.close()
	def update_event(self,event_name, description, criteria, location, start_date, end_date, event_id):
		"""update"""
		conn = sqlite3.connect(self.db_name)
		cursor = conn.cursor()
		print(event_name, description, criteria, location, start_date, end_date, event_id)
		cursor.execute('''
			UPDATE event_list
			SET event_name = ?, description = ?, criteria = ?, location = ?, start_date = ?, end_date = ?
			WHERE event_id = ?
		''', (event_name, description, criteria, location, start_date, end_date, event_id))

		affected = cursor.rowcount
		conn.commit()
		conn.close()
		return affected > 0
	


	# Siva's database functions
	def insert_story(self, title, date, description, account_id, sentiment, image_file, latitude=None, longitude=None):
		"""Insert a new shared story (Now with Location Support!)"""
		conn = sqlite3.connect(self.db_name)
		cursor = conn.cursor()
		cursor.execute('''
			INSERT INTO stories (title, date, description, account_id, sentiment, image_file, latitude, longitude)
			VALUES (?, ?, ?, ?, ?, ?, ?, ?)
		''', (title, date, description, account_id, sentiment, image_file, latitude, longitude))
		conn.commit()
		conn.close()

	def get_all_stories(self):
		"""Retrieve all stories ordered by date, WITH the author's NAME"""
		conn = sqlite3.connect(self.db_name)
		cursor = conn.cursor()
		cursor.execute('''
			SELECT stories.*, accounts.name
			FROM stories 
			LEFT JOIN accounts ON stories.account_id = accounts.account_id 
			ORDER BY stories.date DESC
		''')
		data = cursor.fetchall()
		conn.close()
		return data

	def get_story_by_id(self, story_id):
		conn = sqlite3.connect(self.db_name)
		cursor = conn.cursor()
		cursor.execute("SELECT * FROM stories WHERE story_id = ?", (story_id,))
		story = cursor.fetchone()
		conn.close()
		return story

	def delete_story(self, story_id):
		conn = sqlite3.connect(self.db_name)
		cursor = conn.cursor()
		cursor.execute("DELETE FROM stories WHERE story_id = ?", (story_id,))
		conn.commit()
		conn.close()
		return True

	def update_story(self, story_id, title, date, description, sentiment, image_file):
		conn = sqlite3.connect(self.db_name)
		cursor = conn.cursor()
		cursor.execute("""
			UPDATE stories 
			SET title=?, date=?, description=?, sentiment=?, image_file=?
			WHERE story_id=?
		""", (title, date, description, sentiment, image_file, story_id))
		conn.commit()
		conn.close()
		return True

	def update_story_with_todays_view(self, story_id, todays_image_file, todays_comment):
		"""Updates a story with the modern day comparison photo/comment"""
		conn = sqlite3.connect(self.db_name)
		cursor = conn.cursor()
		cursor.execute("""
			UPDATE stories 
			SET todays_image_file=?, todays_comment=?
			WHERE story_id=?
		""", (todays_image_file, todays_comment, story_id))
		conn.commit()
		conn.close()
		return True

	def get_stories_by_account(self, account_id):
		"""Gets only the stories created by a specific user"""
		conn = sqlite3.connect(self.db_name)
		cursor = conn.cursor()
		cursor.execute('SELECT * FROM stories WHERE account_id = ? ORDER BY date DESC', (account_id,))
		data = cursor.fetchall()
		conn.close()
		return data
		
	def insert_comment(self, story_id, user_id, text):
		conn = sqlite3.connect(self.db_name)
		cursor = conn.cursor()
		cursor.execute("INSERT INTO Comment (story_id, user_id, comment_text) VALUES (?, ?, ?)", (story_id, user_id, text))
		conn.commit()
		
		new_comment_id = cursor.lastrowid
		
		conn.close()
		return new_comment_id 
	
	def get_comments_by_story_id(self, story_id):
		conn = sqlite3.connect(self.db_name)
		cursor = conn.cursor()
		query = """
			SELECT Comment.comment_id, Comment.user_id, Comment.comment_text, accounts.name, Comment.timestamp
			FROM Comment
			JOIN accounts ON Comment.user_id = accounts.account_id
			WHERE Comment.story_id = ?
			ORDER BY Comment.timestamp ASC
		"""
		cursor.execute(query, (story_id,))
		comments = cursor.fetchall()
		conn.close()
		return comments

	def delete_comment(self, comment_id):
		conn = sqlite3.connect(self.db_name)
		cursor = conn.cursor()
		cursor.execute("DELETE FROM Comment WHERE comment_id = ?", (comment_id,))
		conn.commit()
		conn.close()
		return True
	
	def toggle_like(self, story_id, user_id):
		"""Adds a like if not exists, removes it if it does (Like Instagram)"""
		conn = sqlite3.connect(self.db_name)
		cursor = conn.cursor()
		cursor.execute("SELECT * FROM story_likes WHERE story_id = ? AND user_id = ?", (story_id, user_id))
		exists = cursor.fetchone()
		
		if exists:
			cursor.execute("DELETE FROM story_likes WHERE story_id = ? AND user_id = ?", (story_id, user_id))
			action = 'unliked'
		else:
			cursor.execute("INSERT INTO story_likes (story_id, user_id) VALUES (?, ?)", (story_id, user_id))
			action = 'liked'
			
		conn.commit()
		conn.close()
		return action

	def get_like_count(self, story_id):
		"""Counts how many likes a story has"""
		conn = sqlite3.connect(self.db_name)
		cursor = conn.cursor()
		cursor.execute("SELECT COUNT(*) FROM story_likes WHERE story_id = ?", (story_id,))
		count = cursor.fetchone()[0]
		conn.close()
		return count

	def has_user_liked(self, story_id, user_id):
		"""Returns True if the user has already liked this story"""
		conn = sqlite3.connect(self.db_name)
		cursor = conn.cursor()
		cursor.execute("SELECT 1 FROM story_likes WHERE story_id = ? AND user_id = ?", (story_id, user_id))
		liked = cursor.fetchone()
		conn.close()
		return liked is not None