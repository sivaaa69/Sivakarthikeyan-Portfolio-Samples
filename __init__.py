import typing
import markupsafe
from flask import Flask, render_template, request, redirect, url_for, session, abort, flash, jsonify
from Forms import *
from database import DatabaseHelper
from Accounts import Account
from Groups import Group
from Events import Event
from communications import registerCommunicationsModules
from story import Story   
import os   
from werkzeug.utils import secure_filename 
from textblob import TextBlob
from datetime import datetime, timedelta
import time
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY','secretkey')
# Second one is fallback key

# Initialize database helper
db_helper = DatabaseHelper()

@app.route('/')
def home():
	session.pop('signup_step', None)
	session.pop('signup_data', None)
	session.pop('update_step', None)
	session.pop('update_data', None)

	forumStat: tuple[int, int, int, int] = (
		db_helper.getForumThreadCount(0),
		db_helper.getForumPostCount(0),
		db_helper.getForumThreadCount(1),
		db_helper.getForumPostCount(1)
	)
	onlineUsers: list[tuple[int, str]] = db_helper.getOnlineUsers()
	all_stories = db_helper.get_all_stories()
	story_count = len(all_stories)


	return render_template('home.html', forumStat=forumStat, onlineUsers=onlineUsers, hide_back_button=True, story_count=story_count)



# You Sae's routes
@app.before_request
def check_login():
	if 'last_activity' in session and 'account_id' in session:
		try:
			last_activity = datetime.fromisoformat(session['last_activity'])
			if datetime.now() - last_activity > timedelta(minutes=15):
				session.clear()
				session['session_expired'] = "Your session has expired due to inactivity. Please log in again."
				return redirect(url_for('login'))
		except (ValueError, TypeError):
			session.clear()
	
	if 'account_id' in session:
		session['last_activity'] = datetime.now().isoformat()

	restricted_routes = {
		'update_account', 'delete_account', 'retrieve_groups', 'create_group', 
		'update_group', 'delete_group', 'join_group', 'leave_group',
		'view_group', 'join_group_by_link', "messages", "newpost", 
		'create_story', 'group_send_invites', 'group_search_user',
		'update_story', 'delete_story', 'my_contributions', 'add_todays_view',
		'add_comment', 'delete_comment', 'like_story', 'update_event'
	}

	if request.endpoint in restricted_routes and 'account_id' not in session:
		session['next_url'] = request.url
		session['login_required'] = "Please log in to access this page"
		return redirect(url_for('login'))
	
	admin_only_routes = {
		'accounts_admin', 'groups_admin', 'support_request_admin', 'mark_support_status', 
		'update_account_role','event_admin', 'update_group_participants', 'transfer_group_ownership'
	}
	if request.endpoint in admin_only_routes:
		if 'account_id' not in session:
			session['next_url'] = request.url
			session['login_required'] = "Admin access required. Please log in."
			return redirect(url_for('login'))
		if 'role' not in session or session['role'] != 'admin':
			abort(403)

@app.errorhandler(404)
def page_not_found(e):
	return render_template('error404.html', hide_back_button=True), 404

@app.errorhandler(403)
def unauthorised_access(e):
	return render_template('error403.html', hide_back_button=True), 403

PROFILE_PICTURE_FOLDER = 'static/img/profile_pictures'
os.makedirs(PROFILE_PICTURE_FOLDER, exist_ok=True)
app.config['PROFILE_PICTURE_FOLDER'] = PROFILE_PICTURE_FOLDER

@app.route('/createAccount', methods=['GET', 'POST'])
def create_account():
	if 'signup_data' not in session:
		session['signup_data'] = {}
		session['signup_step'] = 1

	step = session['signup_step']
	error = None

	if request.method == 'POST':
		create_account_form1 = CreateAccount1Form(request.form)
		create_account_form2 = CreateAccount2Form(request.form)
		create_account_form3 = CreateAccount3Form(request.form)

		if 'back' in request.form:
			session['signup_step'] = max(1, step-1)
			return redirect(url_for('create_account'))
		
		elif step == 1 and create_account_form1.validate():
			email = create_account_form1.email.data
			try:
				account_exist = db_helper.get_account_by_email(email)
			except Exception as e:
				print("Error checking account exists:", e)
				return render_template('createAccount.html', error=error, step=step, form1=create_account_form1, form2=create_account_form2, form3=create_account_form3)

			if account_exist:
				error = "This email is already registered. Please use another"
				return render_template('createAccount.html', error=error, step=step, form1=create_account_form1, form2=create_account_form2, form3=create_account_form3)
			
			data = create_account_form1.data.copy()
			if isinstance(data.get('DOB'), str):
				try:
					data['DOB'] = datetime.strptime(data['DOB'], '%Y-%m-%d').date()
					# Reference: https://www.geeksforgeeks.org/python/python-datetime-strptime-function/
				except ValueError:
					pass
			session['signup_data'].update(data)
			
			session['signup_step'] = 2
			return redirect(url_for('create_account'))
			
		elif step == 2 and create_account_form2.validate():
			session['signup_data'].update(create_account_form2.data)
			
			if 'profile_picture' in request.files:
				file = request.files['profile_picture']
				if file and file.filename != '':
					file.seek(0, 2)
					file_size = file.tell()
					file.seek(0)
					
					if file_size > 5 * 1024 * 1024:
						error = "Profile picture must be less than 5MB"
						return render_template('createAccount.html', error=error, step=step, form1=create_account_form1, form2=create_account_form2, form3=create_account_form3)
				
					filename = secure_filename(file.filename)
					timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
					# Reference: https://www.geeksforgeeks.org/python/python-strftime-function/
					filename_with_timestamp = f"{timestamp}_{filename}"
					filepath = f"{app.config['PROFILE_PICTURE_FOLDER']}/{filename_with_timestamp}"
					file.save(filepath)
					session['signup_data']['profile_picture'] = filename_with_timestamp
	
			session['signup_step'] = 3
			return redirect(url_for('create_account'))
		
		elif step == 3 and create_account_form3.validate():
			try:
				data = session.get('signup_data')
				data_dob = data.get('DOB')
				
				if isinstance(data_dob, str):
					for format in ('%Y-%m-%d', '%a, %d %b %Y %H:%M:%S %Z'):
						try:
							dob = datetime.strptime(data_dob, format).date()
							break
						except ValueError:
							continue
				else:
					dob = data_dob

				account_id = db_helper.insert_account(
					name=data['name'],
					DOB=dob,
					contact_number=data['contact_number'],
					email=data['email'],
					password=data['password'],
					gender=data['gender'],
					travel_level=data.get('travel_level'),
					bucket_list=data.get('bucket_list'),
					bio=data.get('bio', ''),
					profile_picture=data.get('profile_picture')
				)
				account_data = db_helper.get_account_by_id(account_id)

				if account_data:
					account = Account.from_database_row(account_data)
					print(f"{account.get_name()} was stored successfully with account_id == {account.get_account_id()}")
					session['name'] = account.get_name()
					session['signup_step'] = 4
					return redirect(url_for('create_account'))

			except Exception as e:
				print("Error inserting account:", e)
			   
	else:
		data = session.get('signup_data')
		create_account_form1 = CreateAccount1Form(data=session.get('signup_data'))
		create_account_form2 = CreateAccount2Form(data=session.get('signup_data'))
		create_account_form3 = CreateAccount3Form(data=session.get('signup_data'))
		dob = data.get('DOB')
		if isinstance(dob, str):
			for format in ['%Y-%m-%d', '%a, %d %b %Y %H:%M:%S %Z']:
				try:
					create_account_form1.DOB.data = datetime.strptime(dob, format).date()
					break
				except ValueError:
					continue

	return render_template('createAccount.html', error=error, step=step, form1=create_account_form1, form2=create_account_form2, form3=create_account_form3)

@app.route('/resetPassword', methods=['GET', 'POST'])
def reset_password():
	reset_password_form = ResetPasswordForm(request.form)
	error = None
	
	if request.method == 'POST' and reset_password_form.validate():
		try:
			try:
				account_exist = db_helper.get_account_by_email(reset_password_form.email.data)
			except Exception as e:
				print("Error checking account exists:", e)
				return render_template('resetPassword.html', form5=reset_password_form, error=error)

			if not account_exist:
				error = "Invalid Email Address"
			else:
				try:
					success = db_helper.update_account_password(
						email=reset_password_form.email.data,
						new_password=reset_password_form.new_password.data
					)
				except Exception as e:
					print("Error updating password:", e)
					return render_template('resetPassword.html', form5=reset_password_form, error=error)

				if success:
					account = Account.from_database_row(account_exist)
					session['password_updated'] = account.get_name()
					print(f"Password for {account.get_name()} (account_id={account.get_account_id()}) updated successfully.")
					return redirect(url_for('login'))
				else:
					print(f"Failed to update password for {account.get_name()} (account_id={account.get_account_id()})")

		except Exception as e:
			print(f"Error updating password: {e}")
			error = "An error occurred while updating the password, please try again"
			
	return render_template('resetPassword.html', form5=reset_password_form, error=error)

@app.route('/updateAccount/<int:id>/', methods=['GET', 'POST'])
def update_account(id):
	if 'update_account_id' in session and session['update_account_id'] != id:
		session.pop('update_step', None)
		session.pop('update_data', None)
	session['update_account_id'] = id
	
	if session.get('account_id') != id and session.get('role') != 'admin':
		abort(403)

	update_account_form1 = CreateAccount1Form(request.form)
	update_account_form2 = CreateAccount2Form(request.form)
	
	if 'update_step' not in session:
		session['update_step'] = 1
		session['update_data'] = {}
	
	step = session['update_step']
	name_error = None
	email_error = None

	account_data = db_helper.get_account_by_id(id)
	if account_data:
		account = Account.from_database_row(account_data)
	else:
		abort(404)
	
	admin_editing = session.get('role') == 'admin' and session.get('account_id') != id

	if request.method == 'POST':

		if 'back' in request.form:
			session['update_step'] = max(1, step-1)
			return redirect(url_for('update_account', id=id))
		
		elif step == 1 and update_account_form1.validate():
			if account.get_email() == 'admin@voiddeck.com':
				if update_account_form1.name.data != "System Admin":
					name_error = "System Admin's name cannot be changed."
				elif update_account_form1.email.data != account.get_email():
					email_error = "System Admin's email cannot be changed."

			email = update_account_form1.email.data
			try:
				account_exist = db_helper.get_account_by_email(email)
				if account_exist and account_exist[0] != id:
					email_error = "This email is already registered. Please use another"
			except Exception as e:
				print("Error checking account exists:", e)
				email_error = "Unable to verify email."
			
			if name_error or email_error:
				return render_template('updateAccount.html', name_error=name_error, email_error=email_error, step=step, form1=update_account_form1, form2=update_account_form2, admin_editing=admin_editing)
				
			data = update_account_form1.data.copy()
			if isinstance(data.get('DOB'), str):
				try:
					data['DOB'] = datetime.strptime(data['DOB'], '%Y-%m-%d').date()
				except ValueError:
					pass

			session['update_data'].update(data)
			session['update_step'] = 2
			return redirect(url_for('update_account', id=id))
				
		elif step == 2 and update_account_form2.validate():
			session['update_data'].update(update_account_form2.data)
			
			if 'remove_picture' in request.form:
				session['update_data']['profile_picture'] = None
			elif 'profile_picture' in request.files:
				file = request.files['profile_picture']
				if file and file.filename != '':
					filename = secure_filename(file.filename)
					timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
					filename_with_timestamp = f"{timestamp}_{filename}"
					filepath = f"{app.config['PROFILE_PICTURE_FOLDER']}/{filename_with_timestamp}"
					file.save(filepath)
					session['update_data']['profile_picture'] = filename_with_timestamp
				elif account:
					session['update_data']['profile_picture'] = account.get_profile_picture()

			data = session['update_data']
			try:
				success = db_helper.update_account(
					account_id=id,
					name=data['name'],
					DOB=data['DOB'],
					contact_number=data['contact_number'],
					email=data['email'],
					password=data['password'],
					gender=data['gender'],
					travel_level=data.get('travel_level'),
					bucket_list=data.get('bucket_list'),
					bio=data.get('bio', ''),
					profile_picture=data.get('profile_picture')
				)

				if success:
					account_data = db_helper.get_account_by_id(id)
					account = Account.from_database_row(account_data)
					print(f"{account.get_name()} was updated successfully with account_id == {account.get_account_id()}")
					
					if session.get('account_id') == id:
						session['username'] = account.get_name()
						session['profile_picture'] = account.get_profile_picture()
						session['role'] = account.get_role()
					
					session['account_updated'] = account.get_name()
					session['update_step'] = 3
					return redirect(url_for('update_account', id=id))
				
			except Exception as e:
				print("Error updating account:", e)
				
	else:
		if account:
			data = session.get('update_data')
			dob = data.get('DOB', account.get_DOB())
			if isinstance(dob, str):
				for format in ['%Y-%m-%d', '%a, %d %b %Y %H:%M:%S %Z']:
					try:
						dob = datetime.strptime(dob, format).date()
						session['update_data']['DOB'] = dob
						break
					except ValueError:
						continue
					
			update_account_form1.DOB.data = dob

			for field in ['name', 'contact_number', 'email', 'gender', 'password']:
				getattr(update_account_form1, field).data = session['update_data'].get(field, getattr(account, f"get_{field}")())

			for field in ['travel_level', 'bucket_list', 'bio']:
				getattr(update_account_form2, field).data = session['update_data'].get(field, getattr(account, f"get_{field}")())
			
	return render_template('updateAccount.html', name_error=name_error, email_error=email_error, step=step, form1=update_account_form1, form2=update_account_form2, admin_editing=admin_editing)
	
@app.route('/admin/updateAccountRole/<int:account_id>/', methods=['GET', 'POST'])
def update_account_role(account_id):
	if 'role' not in session or session['role'] != 'admin':
		abort(403)

	update_account_role_form = UpdateRoleForm(request.form)
	error = None

	account_data = db_helper.get_account_by_id(account_id)
	if account_data:
		account = Account.from_database_row(account_data)
		if account.get_email() == 'admin@voiddeck.com':
			session['error'] = "System Administrator role cannot be changed."
			return redirect(url_for('accounts_admin'))
	else:
		abort(404)

	try:
		if request.method == 'POST' and update_account_role_form.validate():
			new_role = update_account_role_form.role.data

			if session.get('account_id') == account_id and session.get('role') == 'admin' and new_role != 'admin':
				error = "Admins are not allowed to demote themselves. Please contact the System Administrator for help."
				update_account_role_form.role.data = account.get_role()
				return render_template('updateAccountRole.html', form9=update_account_role_form, account=account, error=error)
			
			try:
				success = db_helper.update_account_role(
					account_id, 
					new_role=update_account_role_form.role.data
					)
			except Exception as e:
				print(f"Error updating role for account_id={account_id}:", e)
				error = "Failed to update role. Try again."
				return render_template('updateAccountRole.html', form9=update_account_role_form, account=account, error=error)

			if success:
				session['role_updated'] = f"{account.get_name()}'s role has been successfully updated to {new_role}."
				print(f"Role for {account.get_name()} (ID={account_id}) updated to {new_role}")
				if session['account_id'] == account_id:
					session['role'] = new_role
				return redirect(url_for('accounts_admin'))
				
			else:
				error = "Role update failed. No changes were made."
		else:
			update_account_role_form.role.data = account.get_role()

	except Exception as e:
		print(f"Error loading account_id={account_id}:", e)
		error = "An error occurred while loading the account."

	return render_template('updateAccountRole.html', form9=update_account_role_form, account=account, error=error)

@app.route('/deleteAccount/<int:account_id>/', methods=['POST'])
def delete_account(account_id):
	if session['account_id'] != account_id and session['role'] != 'admin':
		abort(403)
	try:
		account_data = db_helper.get_account_by_id(account_id)

		if account_data:
			account = Account.from_database_row(account_data)

			if account.get_name().lower() == "system admin" and session['role'] == 'admin':
				session['account_deleted'] = "System Admin account cannot be deleted!"
				return redirect(url_for('home'))
			
			success = db_helper.delete_account(account_id)

			if success:
				print(f"Account {account.get_name()} ({account.get_account_id()}) deleted successfully")
				if session['role'] == 'admin' and session['account_id'] != account_id:
					session['account_deleted'] = f"{account.get_name()} has been deleted."
					return redirect(url_for('accounts_admin'))

				session.clear()
				session['account_deleted'] = "Your account has been deleted successfully."
				return redirect(url_for('home'))
			else:
				print(f"Failed to delete account {account.get_name()}")

	except Exception as e:
		print(f"Error deleting account: {e}")
	
	return redirect(url_for('home'))

@app.route('/login', methods=['GET', 'POST'])
def login():
	login_form = LoginForm(request.form)
	error = None
	account_data = None 
	
	if request.method == 'POST' and login_form.validate():
		try:
			account_data = db_helper.check_account(
				email=login_form.email.data, 
				password = login_form.password.data
			)

			if account_data:
				account = Account.from_database_row(account_data)
				session['account_id'] = account.get_account_id()
				session['username'] = account.get_name()
				session['profile_picture'] = account.get_profile_picture()
				session['role'] = account.get_role()
				session['login_success'] = f"Welcome back, {session['username']}"
				if session['role'] == 'admin':
					session['login_success'] = f"Welcome back, {session['username']}, actions here are powerful. Proceed carefully!"

				next_url = session.pop('next_url', None)
				if next_url:
					return redirect(next_url)
				
				return redirect(url_for('home'))
			else:
				error = "Invalid email or password. Try resetting your password."
		except Exception as e:
			print("Error logging in:", e)

	return render_template('login.html', form4=login_form, error=error)

@app.route('/signOut')
def sign_out():
	session['signed_out'] = "Signed out successfully."  
	keep_session = ['signed_out']

	for key in list(session.keys()):
		if key not in keep_session:
			session.pop(key)

	return redirect(url_for('home'))

@app.route('/help', methods=['GET', 'POST'])
def get_help():
	request_support_form = RequestSupportForm(request.form)
	error = None

	if request.method == 'POST' and request_support_form.validate():
		try:
			account_exist = db_helper.get_account_by_email(request_support_form.email.data)
		except Exception as e:
			print("Error checking account exists:", e)
			return render_template('help.html', form6=request_support_form, error=error)

		if not account_exist:
			error = "Email is not registered. You must register an account via 'Sign Up' to request support."
		else:
			try:
				request_id = db_helper.insert_support_request(
					name=request_support_form.name.data,
					email=request_support_form.email.data,
					problem=request_support_form.problem.data
				)
				
				request_data = db_helper.get_support_request_by_id(request_id)
				if request_data:
					print(f"Support request stored successfully with id == {request_id}")
					session['request_created'] = "Your request has been created successfully."

				return redirect(url_for('get_help'))
			
			except Exception as e:
				print(f"Error storing request: {e}")
	
	return render_template('help.html', form6=request_support_form, error=error)

@app.route('/retrieveGroups')
def retrieve_groups():
	session.pop('create_group_data', None)
	session.pop('create_group_step', None)
	session.pop('update_group_step', None)

	joined_groups = None
	other_groups = None

	account_id = session.get('account_id')
	if not account_id:
		return redirect(url_for('login'))

	try:
		joined_data = db_helper.get_groups_by_account(account_id)
		joined_groups = [Group.from_database_row(row) for row in joined_data]

		other_data = db_helper.get_groups_not_joined_by_account(account_id)
		other_groups = [Group.from_database_row(row) for row in other_data]
	except Exception as e:
		print(f"Error retrieving groups: {e}")
	
	return render_template('retrieveGroup.html', joined_groups=joined_groups, other_groups=other_groups)

@app.route('/group/search_user', methods=['POST'])
def group_search_user():
	username = request.form.get('username', '').strip()
	group_id = request.form.get('group_id', '').strip()
	
	if not username:
		return jsonify({'error': 'Please enter a username to search'})
	
	if not group_id:
		return jsonify({'error': 'Group not found'})
	
	try:
		group_id = int(group_id)
	except ValueError:
		return jsonify({'error': 'Invalid group ID'})
	
	try:
		group_data = db_helper.get_group_by_id(group_id)
		if not group_data:
			return jsonify({'error': 'Group not found'})
		
		group = Group.from_database_row(group_data)
		if not group.is_owner(session.get('account_id')):
			return jsonify({'error': 'Only the group owner can invite members'})
		
		if group.is_full():
			return jsonify({'error': 'Group is already full'})
		
	except Exception as e:
		print(f"Error verifying group: {e}")
		return jsonify({'error': 'Error verifying group'})
	
	try:
		users = db_helper.search_users_for_group_invite(
			username, 
			group_id, 
			session.get('account_id')
		)
		if not users:
			return jsonify({'error': f'No users found matching search "{username}"'})
		
		results = []
		for user in users:
			results.append({
				'id': user[0],
				'name': user[1],
				'avatar': user[2] if user[2] else '../default_avatar.png'
			})
		return jsonify({'results': results})
		
	except Exception as e:
		print(f"Error searching users: {e}")
		return jsonify({'error': 'An error occurred while searching'})


@app.route('/group/send_invites', methods=['POST'])
def group_send_invites():
	# Using John's notifications
	group_id = request.form.get('group_id', '').strip()
	member_ids = request.form.get('member_ids', '').strip()
	
	if not group_id or not member_ids:
		return jsonify({'success': False, 'error': 'Missing required information'})
	
	try:
		group_id = int(group_id)
		member_id_list = [int(id.strip()) for id in member_ids.split(',') if id.strip()]
	except ValueError:
		return jsonify({'success': False, 'error': 'Invalid data provided'})
	
	if not member_id_list:
		return jsonify({'success': False, 'error': 'No users selected'})
	
	try:
		group_data = db_helper.get_group_by_id(group_id)
		if not group_data:
			return jsonify({'success': False, 'error': 'Group not found'})
		
		group = Group.from_database_row(group_data)
		if not group.is_owner(session.get('account_id')):
			return jsonify({'success': False, 'error': 'Only the group owner can invite members'})
		
		current_participants = group.get_participants_count()
		max_participants = group.get_max_participants()
		
		if current_participants + len(member_id_list) > max_participants:
			return jsonify({
				'success': False, 
				'error': f'Cannot invite {len(member_id_list)} member(s). Group will exceed maximum capacity ({max_participants} members).'
			})
		
	except Exception as e:
		print(f"Error verifying group: {e}")
		return jsonify({'success': False, 'error': 'Error verifying group'})
	
	invited_count = 0
	already_members = []
	already_invited = []
	
	for member_id in member_id_list:
		try:
			user_data = db_helper.get_account_by_id(member_id)
			if not user_data:
				continue

			participant_ids = db_helper.get_group_participants(group_id)
			if member_id in participant_ids:
				already_members.append(member_id)
				continue
			if db_helper.has_pending_group_invite(member_id, group_id):
				already_invited.append(member_id)
				continue

			success = db_helper.create_group_invite_notification(
				session.get('account_id'),
				member_id,
				group_id
			)
			if success:
				invited_count += 1
			
		except Exception as e:
			print(f"Error inviting user {member_id}: {e}")
	
	if invited_count == 0:
		if already_members:
			return jsonify({'success': False, 'error': 'All selected users are already group members'})
		elif already_invited:
			return jsonify({'success': False, 'error': 'All selected users have already been invited'})
		else:
			return jsonify({'success': False, 'error': 'Failed to send invitations'})
	
	message = f'{invited_count} invitation(s) sent successfully.'
	if already_members:
		message += f' {len(already_members)} user(s) were already members.'
	if already_invited:
		message += f' {len(already_invited)} user(s) already have pending invites.'
	
	return jsonify({'success': True, 'message': message})

@app.route('/createGroup', methods=['GET', 'POST'])
def create_group():
	if 'create_group_data' not in session:
		session['create_group_data'] = {}
		session['create_group_step'] = 1

	step = session['create_group_step']
	error = None

	if request.method == 'POST':
		create_group_form1 = CreateGroupForm1(request.form)
		create_group_form2 = CreateGroupForm2(request.form)

		if 'back' in request.form:
			session['create_group_step'] = max(1, step-1)
			step = session['create_group_step']
			return redirect(url_for('create_group'))
		
		elif step == 1 and create_group_form1.validate():
			name = create_group_form1.name.data
			group_exist = db_helper.get_group_by_name(name)

			if group_exist:
				error = "This group name is already registered. Please use another name"
				return render_template('createGroup.html', error=error, step=step, form7=create_group_form1, form8=create_group_form2)
			session['create_group_data'].update(create_group_form1.data)
			session['create_group_step'] = 2
			return redirect(url_for('create_group'))
			
		elif step == 2 and create_group_form2.validate():
			data = session['create_group_data']
			try:
				owner_id = session['account_id']
				group_id = db_helper.insert_group(
					owner_id=owner_id,
					group_name=data['name'],
					travel_type=data['travel_type'],
					max_participants=data['max_participants'],
					description=data.get('description', '')
				)

				group_data = db_helper.get_group_by_id(group_id)

				if group_data:
					db_helper.insert_account_group(owner_id, group_id)
					group = Group.from_database_row(group_data)
					print(f"{group.get_group_name()} was stored successfully with group_id == {group.get_group_id()}")
					session['new_group_id'] = group.get_group_id()
					session['create_group_step'] = 3
					return redirect(url_for('create_group'))

			except Exception as e:
				print("Error inserting group:", e)
				error = "Unexpected error occurred, please try again"
	else:
		create_group_form1 = CreateGroupForm1(data=session.get('create_group_data'))
		create_group_form2 = CreateGroupForm2(data=session.get('create_group_data'))

	return render_template('createGroup.html', error=error, step=step, form7=create_group_form1, form8=create_group_form2)

@app.route('/updateGroup/<int:group_id>/', methods=['GET', 'POST'])
def update_group(group_id):
	group_data = db_helper.get_group_by_id(group_id)
	if not group_data:
		abort(404)
	account_id = session['account_id']

	if group_data:
		group = Group.from_database_row(group_data)

		if not group.is_owner(account_id) and session['role'] != 'admin':
			abort(403)
	else:
		abort(404)

	update_group_form = CreateGroupForm1(request.form)

	if 'account_id' not in session:
		return redirect(url_for('login'))

	if 'update_group_step' not in session:
		session['update_group_step'] = 1

	step = session['update_group_step']
	error = None 
	error2 = None

	if step == 2 and request.method == 'GET':
		session['update_group_step'] = 1

	if request.method == 'POST':
		if step == 1 and update_group_form.validate():
			group_name = update_group_form.name.data
			group_exist = db_helper.get_group_by_name(group_name)
	
			if group_exist and group_exist[0] != group_id:
				error = "This group name is already registered. Please use another"
				return render_template('updateGroup.html', error=error, error2=error2, step=step, form7=update_group_form, group=group)

			try:
				current_participants = db_helper.get_group_participants(group_id)
				current_count = len(current_participants)
				new_max_participants = update_group_form.max_participants.data

				if new_max_participants < current_count:
					error2 = f"Max participants cannot be less than the current number of participants ({current_count})"
					return render_template('updateGroup.html', error=error, error2=error2, step=step, form7=update_group_form, group=group)
				
				success = db_helper.update_group(
					group_id=group_id,
					group_name=update_group_form.name.data,
					travel_type=update_group_form.travel_type.data,
					max_participants=update_group_form.max_participants.data,
					description=update_group_form.description.data
				)

				if success:
					group_data = db_helper.get_group_by_id(group_id)
					group = Group.from_database_row(group_data)
					print(f"{group.get_group_name()} was updated successfully with group_id == {group.get_group_id()}")

					session['group_updated'] = group.get_group_name()
					session['update_group_step'] = 2
					return redirect(url_for('update_group', group_id=group_id))
				
			except Exception as e:
				print("Error updating group:", e)
				error = "Unexpected error occurred, please try again."
	else:
		group_data = db_helper.get_group_by_id(group_id) 

		if group_data:
			group = Group.from_database_row(group_data)

			update_group_form.name.data = group.get_group_name()
			update_group_form.travel_type.data = group.get_travel_type()
			update_group_form.max_participants.data = str(group.get_max_participants())
			update_group_form.description.data = group.get_description()

	return render_template('updateGroup.html', error=error, error2=error2, step=step, form7=update_group_form, group=group)

@app.route('/admin/groups/participants/<int:group_id>/')
def update_group_participants(group_id):
	group_data = db_helper.get_group_by_id(group_id)
	if session['role'] != 'admin':
		abort(403)
	if group_data:
		group = Group.from_database_row(group_data)
	else:
		abort(404)

	try:
		participant_ids = db_helper.get_group_participants(group_id)
		participants = []
		for participant_id in participant_ids:
			account_data = db_helper.get_account_by_id(participant_id)
			if account_data:
				account = Account.from_database_row(account_data)
				participants.append({
					'account_id': account.get_account_id(),
					'name': account.get_name(),
					'email': account.get_email(),
					'role': account.get_role()
				})
		
		all_accounts_data = db_helper.get_all_accounts()
		non_participants = []
		for account_data in all_accounts_data:
			account = Account.from_database_row(account_data)
			if account.get_account_id() not in participant_ids:
				non_participants.append({
					'account_id': account.get_account_id(),
					'name': account.get_name(),
					'email': account.get_email(),
					'role': account.get_role()
				})
	except Exception as e:
		print(f"Error loading group participants: {e}")
		return redirect(url_for('groups_admin'))
	
	return render_template('updateGroupParticipants.html', group=group, participants=participants, non_participants=non_participants)

@app.route('/admin/groups/participants/<int:group_id>/transferOwnership', methods=['POST'])
def transfer_group_ownership(group_id):
	try:
		new_owner_id = int(request.form.get('new_owner_id'))
		
		group_data = db_helper.get_group_by_id(group_id)
		new_owner_data = db_helper.get_account_by_id(new_owner_id)
		
		if group_data and new_owner_data:
			group = Group.from_database_row(group_data)
			new_owner = Account.from_database_row(new_owner_data)
			participant_ids = db_helper.get_group_participants(group_id)
			
			if new_owner_id not in participant_ids:
				session['error'] = "Cannot transfer ownership to someone not in the group."
			else:
				success = db_helper.update_group_owner(group_id, new_owner_id)
				if success:
					session['ownership_changed'] = f"Ownership of {group.get_group_name()} has been transferred to {new_owner.get_name()}."
				else:
					session['error'] = "Failed to transfer ownership."
		
	except Exception as e:
		print(f"Error transferring ownership: {e}")
		session['error'] = "An error occurred while transferring ownership."
	
	return redirect(url_for('update_group_participants', group_id=group_id))


@app.route('/deleteGroup/<int:group_id>/', methods=['POST'])
def delete_group(group_id):
	group_data = db_helper.get_group_by_id(group_id)
	account_id = session['account_id']

	if group_data:
		group = Group.from_database_row(group_data)

		if not group.is_owner(account_id) and session['role'] != 'admin':
			abort(403)
	else:
		abort(404)

	try:        
			success = db_helper.delete_group(group_id)

			if success:
				print(f"Group {group.get_group_name()} ({group.get_group_id()}) deleted successfully")
				session['delete_group_success'] = f"Group ({group.get_group_name()}) deleted successfully."
			else:
				print(f"Failed to delete group: {group.get_group_name()}")
	except Exception as e:
		print(f"Error deleting group: {e}")

	if group.is_owner(account_id):
		return redirect(url_for('retrieve_groups'))
	else:
		return redirect(url_for('groups_admin'))

@app.route('/group/<int:group_id>/')
def view_group(group_id):
	try:
		group_data = db_helper.get_group_by_id(group_id)
		
		if group_data:
			group = Group.from_database_row(group_data)
			participant_ids = db_helper.get_group_participants(group_id)
			participants = []
			
			for participant_id in participant_ids:
				account_data = db_helper.get_account_by_id(participant_id)
				if account_data:
					account = Account.from_database_row(account_data)
					participants.append({
						'id': account.get_account_id(),
						'name': account.get_name(),
						'profile_picture': account.get_profile_picture()
					})
		else:
			return redirect(url_for('retrieve_groups'))

	except Exception as e:
		print("Error loading group:", e)
		return redirect(url_for('retrieve_groups'))

	return render_template('group.html', group=group, participants=participants)

@app.route('/group/<int:group_id>/join', methods=['GET'])
def join_group_by_link(group_id):
	if 'account_id' not in session:
		session['next_url'] = request.url
		return redirect(url_for('login'))
	
	account_id = session['account_id']
	
	try:
		group_data = db_helper.get_group_by_id(group_id)
		if not group_data:
			abort(404)
		
		group = Group.from_database_row(group_data)
		participant_ids = db_helper.get_group_participants(group_id)
		
		if account_id in participant_ids:
			session['join_group_error'] = f"You are already a member of this group ({group.get_group_name()})"
		elif group.is_full():
			session['join_group_error'] = f"{group.get_group_name()} is currently full."
		else:
			success = db_helper.insert_account_group(account_id, group_id)
			if success:
				session['join_group_success'] = f"You have joined the group ({group.get_group_name()}) successfully."
			else:
				session['join_group_error'] = "Failed to join the group. Please try again."
			
	except Exception as e:
		print(f"Error joining group by link: {e}")
		session['join_group_error'] = "This group does not exist."
	
	return redirect(url_for('retrieve_groups'))

@app.route('/joinGroup/<int:group_id>/<int:account_id>/', methods=['POST'])
def join_group(group_id, account_id):
	try:
		group_data = db_helper.get_group_by_id(group_id)
		if not group_data:
			return redirect(url_for('retrieve_groups'))
		
		group = Group.from_database_row(group_data)
		success = db_helper.insert_account_group(account_id, group_id)

		if success:
			account_data = db_helper.get_account_by_id(account_id)
			account = Account.from_database_row(account_data)
			if session['account_id'] == account_id:
				session['join_group_success'] = f"You have joined the group ({group.get_group_name()}) successfully."
			else:
				session['join_group_success'] = f"{account.get_name()} was added to ({group.get_group_name()})."
		else:
			session['join_group_error'] = "This group is full."
	except Exception as e:
			print("Error joining group:", e)

	if session['role'] == 'admin':
		return redirect(url_for('update_group_participants', group_id=group_id))
	
	return redirect(url_for('retrieve_groups'))

@app.route('/leaveGroup/<int:group_id>/<int:account_id>/', methods=['POST'])
def leave_group(group_id, account_id):
	try:
		group_data = db_helper.get_group_by_id(group_id)
		if not group_data:
			return redirect(url_for('retrieve_groups'))

		group = Group.from_database_row(group_data)

		if account_id == group.get_owner_id():
			session['error'] = "Group owner cannot be removed, please transfer ownership first."
			if session['role'] == 'admin':
				return redirect(url_for('update_group_participants', group_id=group_id))
			return redirect(url_for('retrieve_groups'))
		
		success = db_helper.delete_account_group(account_id, group_id)    
		if success:
			account_data = db_helper.get_account_by_id(account_id)
			account = Account.from_database_row(account_data)
			if session['account_id'] == account_id:
				session['leave_group_success'] = f"You have left the group ({group.get_group_name()}) successfully."
			else:
				session['leave_group_success'] = f"{account.get_name()} was removed from ({group.get_group_name()})."
	except Exception as e:
			print("Error joining group:", e)
	
	if session['role'] == 'admin':
		return redirect(url_for('update_group_participants', group_id=group_id))
	
	return redirect(url_for('retrieve_groups'))

@app.route('/admin/accounts/')
def accounts_admin():
	if session['role'] != 'admin':
		abort(403)
	try:
		accounts_data = db_helper.get_all_accounts()
		accounts = []
		for account in accounts_data:
			account_data = Account.from_database_row(account)
			accounts.append(account_data)
	except Exception as e:
		print(f"Error loading accounts:", e)
		return redirect(url_for('home'))
	
	return render_template('accountsAdmin.html', accounts=accounts)

@app.route('/admin/groups/')
def groups_admin():   
	if session['role'] != 'admin':
		abort(403) 
	try:
		all_groups_data = db_helper.get_all_groups()
		groups = []
		for group_data in all_groups_data:
			group = Group.from_database_row(group_data)
			groups.append(group)
		
		groups_owners = []
		for group in groups:
			owner_data = db_helper.get_account_by_id(group.get_owner_id())
			if owner_data:
				owner_account = Account.from_database_row(owner_data)
				owner_name = owner_account.get_name()
			else:
				owner_name = 'Unknown'

			groups_owners.append({
				'group': group,
				'owner_name': owner_name
			})
		
		return render_template('groupsAdmin.html', groups=groups_owners)
	except Exception as e:
		print(f"Error loading groups:", e)
		return redirect(url_for('home'))

@app.route('/admin/supportRequests/')
def support_request_admin():
	if session['role'] != 'admin':
		abort(403) 

	requests = db_helper.get_all_support_request()
	return render_template('supportRequestsAdmin.html', requests=requests)

@app.route('/admin/markSupportStatus/<int:request_id>/', methods=['POST'])
def mark_support_status(request_id):
	request_data = db_helper.get_support_request_by_id(request_id)
	if not request_data:
		abort(404)

	current_status = request_data[4]
	if current_status == 'Complete':
		new_status = 'Pending'
	else:
		new_status = 'Complete'

	db_helper.update_support_request_status(request_id, new_status)

	if new_status == 'Complete':
		session['support_status_success'] = f"Support request ID #{request_id} marked as Complete."
	else:
		session['support_status_success'] = f"Support request ID #{request_id} marked as Pending."

	return redirect('/admin/supportRequests/')



# John's routes
@app.before_request
def trackUserActivity():
	if (request.endpoint == "static"): return
	
	if (not "account_id" in session): return
	accId: int = int(typing.cast(str, session["account_id"]))

	now: float = time.time()
	last: float = float(session.get("last_seen_ping", 0.))

	if (now - last < 30): return # prevent updating db too frequently
	
	session["last_seen_ping"] = now
	db_helper.updateLastOnline(accId)

@app.template_filter("nl2br")
def nl2br(content: str) -> markupsafe.Markup:
	s: str = str(markupsafe.escape(content))

	s = s.replace("\r\n", "\n").replace("\r", "\n")
	return markupsafe.Markup(s.replace("\n", "<br>\n"))

registerCommunicationsModules(app, db_helper)



# Isaac's routes
@app.route('/events')
def view_event_list():
	return render_template('events.html', event_list=db_helper.get_event_list())
 
@app.route('/event_create', methods=['GET', 'POST'])
def create_event():
	if 'role' not in session or session['role'] != 'admin':
		abort(403)
	create_activity_form = CreateActivityForm(request.form)
	if create_activity_form.submit() and request.method == 'POST':
		event_name=create_activity_form.event_name.data
		description=create_activity_form.description.data
		criteria=create_activity_form.criteria.data
		location=create_activity_form.location.data
		start_date=create_activity_form.start_date.data
		end_date =create_activity_form.end_date.data
		group_id = 0
		db_helper.insert_event(event_name,description,criteria,location,start_date,end_date,group_id)
		return redirect('/events')
	return render_template('event_create.html', create_activity_form=create_activity_form)
	
@app.route('/admin/events/')
def event_admin():
	try:
		event_data = db_helper.get_event_list()
		event = [Event.from_database_row(event) for event in event_data]
	except Exception as e:
		print(f"Error loading accounts:", e)
		return redirect(url_for('home'))
	
	return render_template('eventsAdmin.html', event=event)


@app.route('/update_event/<int:event_id>', methods=['GET','POST'])
def update_event(event_id):
		if 'account_id' not in session:
			return redirect(url_for('login'))
		create_activity_form = CreateActivityForm(request.form)
		if request.method == 'POST' and create_activity_form.validate():
			try:
				success=db_helper.update_event(
					event_id=event_id,
					event_name=create_activity_form.event_name.data,
					description= create_activity_form.description.data,
					criteria=create_activity_form.criteria.data,
					location=create_activity_form.location.data,
					start_date=create_activity_form.start_date.data,
					end_date =create_activity_form.end_date.data
				)
				print (bool(success))
				print(success)
				if success:
					event_data = db_helper.get_event_by_id(event_id)
					print(f"BIG TEXT {event_data}")
					if event_data:
						event = Event.from_database_row(event_data)
						print(f"Event updated successfully with event ID {event.get_event_id()}")
						return redirect(url_for('event_admin'))
				else:
						print(f"Failed to update user with ID {event_id}")
			except Exception as e:
				print(f"Error: {e}")
		return render_template('event_update.html', create_activity_form=create_activity_form)

@app.route('/delete_event/<int:event_id>', methods=['POST'])

def delete_event(event_id):

	try:

		success = db_helper.delete_event(event_id)

		if success:

			print(f"User with ID {event_id} was deleted successfully")

		else:

			print(f"Failed to delete user with ID {event_id}")

	except Exception as e:

		print(f"Error deleting user: {e}")

	return redirect(url_for('event_admin'))


# Siva's routes 
UPLOAD_FOLDER = 'static/img/uploads'
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

@app.template_filter('get_like_count')
def get_like_count_filter(story_id):
	return db_helper.get_like_count(story_id)

@app.template_filter('has_liked')
def has_liked_filter(story_id):
	if 'account_id' in session:
		return db_helper.has_user_liked(story_id, session['account_id'])
	return False

def allowed_file(filename):
	return '.' in filename and \
		   filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@app.route('/createStory', methods=['GET', 'POST'])
def create_story():
	if 'account_id' not in session:
		return redirect(url_for('login'))

	lat = request.args.get('lat')
	lng = request.args.get('lng')

	create_story_form = CreateStoryForm(request.form)

	form_lat = request.form.get('latitude')
	form_lng = request.form.get('longitude')
	
	if request.method == 'POST' and create_story_form.validate():
		filename = None 
		if 'image_file' in request.files:
			file = request.files['image_file']
			if file and allowed_file(file.filename):
				filename = secure_filename(file.filename)
				file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))

		description = create_story_form.description.data
		blob = TextBlob(description)
		sentiment = "Neutral"
		if blob.sentiment.polarity > 0.1: sentiment = "Joyful"
		elif blob.sentiment.polarity < -0.1: sentiment = "Melancholy"
			
		try:
			# 1. SAVE THE STORY
			db_helper.insert_story(
				title=create_story_form.title.data,
				date=str(create_story_form.date.data),
				description=description,
				account_id=session['account_id'],
				sentiment=sentiment,
				image_file=filename,
				latitude=form_lat, 
				longitude=form_lng
			)
			
			# 2. GAMIFICATION (Safely Wrapped)
			badge_type = 'success'
			try:
				user = db_helper.get_account_by_id(session['account_id'])
				if user and isinstance(user[2], int) and user[2] >= 50: 
					badge_type = 'historian'
			except:
				pass

			return redirect(url_for('stories_map', badge=badge_type))
			
		except Exception as e:
			print(f"Database Error: {e}")
		   
	final_lat = form_lat if form_lat else lat
	final_lng = form_lng if form_lng else lng
	
	return render_template('createStory.html', form=create_story_form, lat=final_lat, lng=final_lng)

@app.route('/retrieveStories')
def retrieve_stories():
	db = DatabaseHelper()
	stories_data = db.get_all_stories()
	stories_list = []
	if stories_data: 
		for row in stories_data:
			if len(row) > 8: 
				current_story = Story(row[1], row[2], row[3], row[4], row[5], row[6], row[7], row[8])
				current_story.set_story_id(row[0]) 
				stories_list.append(current_story)
			
	return render_template('retrieveStories.html', stories_list=stories_list, count=len(stories_list))

@app.route('/deleteStory/<int:id>', methods=['POST'])
def delete_story(id):
	if 'account_id' not in session:
		return redirect(url_for('login'))

	db = DatabaseHelper()
	story_data = db.get_story_by_id(id)
	
	if story_data and story_data[4] == session['account_id']:
		if story_data[6]: # image_file
			try:
				os.remove(os.path.join(app.config['UPLOAD_FOLDER'], story_data[6]))
			except:
				pass 
		db.delete_story(id)
	
	return redirect(url_for('my_contributions'))

@app.route('/updateStory/<int:id>', methods=['GET', 'POST'])
def update_story(id):
	if 'account_id' not in session:
		return redirect(url_for('login'))

	db = DatabaseHelper()
	story_data = db.get_story_by_id(id)
	
	if not story_data or story_data[4] != session['account_id']:
		flash("You cannot edit someone else's story!", "danger")
		return redirect(url_for('my_contributions'))

	form = CreateStoryForm(request.form)

	lat = None
	lng = None

	if request.method == 'GET':
		form.title.data = story_data[1]
		form.date.data = datetime.strptime(story_data[2], '%Y-%m-%d')
		form.description.data = story_data[3]
		
		lat = story_data[7]
		lng = story_data[8]

	if request.method == 'POST' and form.validate():
		title = form.title.data
		date = form.date.data.strftime('%Y-%m-%d')
		description = form.description.data
		blob = TextBlob(description)
		sentiment = "Neutral"
		if blob.sentiment.polarity > 0.1: sentiment = "Joyful"
		elif blob.sentiment.polarity < -0.1: sentiment = "Melancholy"

		image_filename = story_data[6] 
		if 'image_file' in request.files:
			file = request.files['image_file']
			if file.filename != '':
				filename = secure_filename(file.filename)
				file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
				image_filename = filename

		db.update_story(id, title, date, description, sentiment, image_filename)
		return redirect(url_for('my_contributions'))

	return render_template('createStory.html', form=form, lat=lat, lng=lng)

# --- 1. INTERACTIVE MAP ROUTE ---
@app.route('/map')
def map_view():
	lat = request.args.get('lat', type=float)
	lng = request.args.get('lng', type=float)
	highlight_id = request.args.get('highlight', type=int) 
	all_stories_data = db_helper.get_all_stories()
	return render_template('map.html', 
						   stories=all_stories_data, 
						   focus_lat=lat, 
						   focus_lng=lng, 
						   highlight_id=highlight_id)

# --- 2. TIME TRAVEL MAP ROUTE ---
@app.route('/stories_map')
def stories_map():
	lat = request.args.get('lat', type=float)
	lng = request.args.get('lng', type=float)
	highlight_id = request.args.get('highlight', type=int)
	db = DatabaseHelper()
	stories = db.get_all_stories()
	stories_data = []
	if stories:
		for row in stories:
			if len(row) > 11 and row[7] and row[8]: 
				stories_data.append({
					'story_id': row[0],
					'title': row[1],
					'date': row[2],
					'year': int(row[2].split('-')[0]),
					'description': row[3],
					'sentiment': row[5],
					'image': row[6],
					'lat': row[7],
					'lng': row[8],
					'todays_image': row[9],
					'todays_comment': row[10],
					'DOB': row[11]
				})
	return render_template('stories_map.html', 
						   stories=stories_data, 
						   focus_lat=lat, 
						   focus_lng=lng, 
						   highlight_id=highlight_id)

@app.route('/addTodaysView/<int:story_id>', methods=['POST'])
def add_todays_view(story_id):
	if 'account_id' not in session:
		return redirect(url_for('login'))

	todays_comment = request.form.get('todays_comment')
	todays_image_file = None

	if 'todays_image' in request.files:
		file = request.files['todays_image']
		if file and allowed_file(file.filename):
			filename = secure_filename(file.filename)
			todays_image_file = str(int(time.time())) + "_" + filename
			file.save(os.path.join(app.config['UPLOAD_FOLDER'], todays_image_file))

	if todays_image_file and todays_comment:
		db = DatabaseHelper()
		db.update_story_with_todays_view(story_id, todays_image_file, todays_comment)
	
	return redirect(url_for('stories_map'))

@app.route('/my_contributions')
def my_contributions():
	if 'account_id' not in session:
		return redirect(url_for('login'))
		
	db = DatabaseHelper()
	stories_data = db.get_stories_by_account(session['account_id'])
	
	stories_list = []
	has_gold = False
	has_blue = False
	
	if stories_data:
		for row in stories_data:
			if len(row) >= 11:
				current_story = Story(
					row[1],
					row[2],
					row[3],
					row[4],
					row[5],
					row[6],
					row[7],
					row[8], 
					row[9],
					row[10]
				)
				current_story.set_story_id(row[0])
				stories_list.append(current_story)
				try:
					date_str = str(row[2])
					year = int(date_str.split('-')[0]) 
					if year < 2000: has_gold = True
					else: has_blue = True
				except: pass

	count = len(stories_list)
	rank = "Newbie Kaki 🐣"
	rank_desc = "Share more stories to become a Regular!"
	progress = 5 
	if count >= 1: progress = (count / 3) * 100
	if count >= 3:
		rank = "Void Deck Regular ☕"
		rank_desc = "You are a familiar face here."
		progress = ((count - 3) / 7) * 100 
	if count >= 10:
		rank = "Kampong Chief 👑"
		rank_desc = "You are a community legend!"
		progress = 100
	if progress > 100: progress = 100
	if progress < 5: progress = 5 

	return render_template('retrieveStories.html', 
						   stories_list=stories_list, 
						   count=count,
						   rank=rank,
						   rank_desc=rank_desc,
						   progress=progress,
						   has_gold=has_gold,
						   has_blue=has_blue)

@app.route('/feed')
def stories_feed():
	comment_form = CommentForm()
	stories_data = db_helper.get_all_stories()
	stories_list = []
	if stories_data:
		for row in stories_data:
			current_story = None
			if len(row) >= 11:
				current_story = Story(
					row[1],
					row[2], 
					row[3], 
					row[4], 
					row[5],
					row[6],
					row[7],
					row[8], 
					row[9], 
					row[10], 
					author_name=row[-1]
				)
				current_story.set_story_id(row[0])

			if current_story:
				s_id = current_story.get_story_id()
				comments = db_helper.get_comments_by_story_id(s_id)
				current_story.comments = comments 
				stories_list.append(current_story)

	return render_template('feed.html', stories=stories_list, count=len(stories_list), comment_form=comment_form)

@app.route('/add_comment/<int:story_id>', methods=['POST'])
def add_comment(story_id: int):
    if 'account_id' not in session:
        return jsonify({'status': 'error', 'message': 'Please log in to comment.'}), 401

    text = request.form.get('comment_text')
    if not text or text.strip() == "":
        return jsonify({'status': 'error', 'message': 'Comment cannot be empty.'}), 400
    
    user_id = session['account_id']
    user_data = db_helper.get_account_by_id(user_id)

    if user_data:
        user_name = user_data[1] 
    else:
        user_name = "Community Member"

    new_comment_id = db_helper.insert_comment(story_id, user_id, text)
    db_helper.createNewMemoryReplyNotif(story_id, int(user_id))
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    return jsonify({
        'status': 'success',
        'comment_id': new_comment_id,
        'user_name': user_name,
        'text': text,
        'timestamp': now,
        'user_id': user_id
    })

@app.route('/delete_comment/<int:comment_id>', methods=['POST'])
def delete_comment(comment_id):

	if 'account_id' not in session:
		return jsonify({'status': 'error', 'message': 'Please log in first.'}), 401

	try:
		db_helper.delete_comment(comment_id)
		return jsonify({'status': 'success', 'comment_id': comment_id})
		
	except Exception as e:
		return jsonify({'status': 'error', 'message': str(e)}), 500

@app.route('/like/<int:story_id>', methods=['POST'])
def like_story(story_id: int):
	if 'account_id' not in session:
		return jsonify({'status': 'error', 'message': 'Please log in to like stories!'}), 401

	user_id = session['account_id']
	action = db_helper.toggle_like(story_id, user_id)
	new_count = db_helper.get_like_count(story_id)
	
	if (action == "liked"):
		db_helper.createNewMemoryLikeNotif(story_id, int(user_id))

	return jsonify({
		'status': 'success',
		'action': action,
		'new_count': new_count
	})


#https://pythonbasics.org/flask-sessions/
#https://www.geeksforgeeks.org/python/how-to-use-flask-session-in-python-flask/

if __name__ == '__main__':
	app.run()