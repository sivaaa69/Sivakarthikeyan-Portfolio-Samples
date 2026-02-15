from wtforms import Form, StringField, RadioField, SelectField, TextAreaField, validators, PasswordField, FileField, BooleanField, IntegerField, DateField, SubmitField
from Accounts import Account
import html

# You Sae's Forms
def sanitise_input(text):
    """Sanitize user input to prevent XSS"""
    if text is None:
        return None
    return html.escape(str(text).strip())

class SanitisedStringField(StringField):
    def process_formdata(self, valuelist):
        if valuelist:
            self.data = sanitise_input(valuelist[0])
        else:
            self.data = ''

class SanitisedTextAreaField(TextAreaField):
    def process_formdata(self, valuelist):
        if valuelist:
            self.data = sanitise_input(valuelist[0])
        else:
            self.data = ''

class CreateAccount1Form(Form):
    name = SanitisedStringField('Full Name *', [
        validators.DataRequired(message="Please enter your full name"),
        validators.Length(min=2, max=100, message="Full name must be between 2-100 characters"),
        validators.Regexp(r'^[A-Za-z\s\'-]+$', message="Name can only contain letters, spaces, hyphens (-), and apostrophes (')")
    ])

    DOB = DateField('Date of Birth *', [
        validators.DataRequired(message="Please select your date of birth"),
        Account.valid_date
    ])
    
    contact_number = SanitisedStringField('Contact Number *', [
        validators.DataRequired(message="Please enter a valid contact number e.g. 90012345"),
        validators.Length(min=8, max=8, message="Contact number must be exactly 8 digits"), 
        validators.Regexp(r'^[689]\d{7}$', message="Contact number should contain digits only and must start with either 6, 8, or 9")
    ])
    
    email = SanitisedStringField('Email *', [
        validators.DataRequired(message="Please enter your email"),
        validators.Length(max=254, message="Email cannot exceed 254 characters"),
        validators.Regexp(r'^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$', message="Please enter a valid email address e.g. example@gmail.com")
    ])
    
    password = PasswordField('Password *', [
        validators.DataRequired(message="Please enter your password"),
        validators.Length(min=8, max=128, message="Password must be between 8-128 characters"),
        validators.Regexp(r'^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)(?=.*[@$!%*?&]).+$', message="Password must include an uppercase, lowercase, number, and special character (@$!%*?&)")
    ])
    
    gender = RadioField('Gender *', [
        validators.DataRequired(message="Please select your gender")],
        choices=[('M', 'Male'), ('F', 'Female'), ('O', 'Prefer not to say')],
        default='O')

class CreateAccount2Form(Form):
    travel_level = SelectField('Travel Level', [
        validators.Optional()],
        choices=[('', 'Select your travel level'), ('starting', 'Starting Out'), ('average', 'Average'), ('advanced', 'Advanced')],
        default='')
    
    bucket_list = SelectField('Bucket List Destination', [
        validators.Optional()], 
        choices=[('', 'Select your bucket list destination'), ('japan', 'Japan'), ('korea', 'South Korea'), ('italy', 'Italy'), ('france', 'France'), ('australia', 'Australia'), ('newzealand', 'New Zealand'), ('others', 'Others')],
        default='')

    bio = SanitisedTextAreaField('Bio', [
        validators.Length(max=500, message="Bio cannot exceed 500 characters"),
        validators.Regexp(r'^[^<>]*$', message="Bio cannot contain special characters like '<' and '>'"),
        validators.Optional()
    ])
    
    profile_picture = FileField('Profile Picture', [
        validators.Regexp(r'.*\.(jpg|jpeg|png)$', message="Profile picture must be either a jpg, jpeg, or png file"),
        validators.Optional()
    ])

class CreateAccount3Form(Form):
    agree = BooleanField('I have reviewed my details and agree to the Terms and Conditions', [
        validators.DataRequired(message="You must agree to continue"),
        validators.AnyOf([True], message="You must agree to continue")
    ])

class LoginForm(Form):
    email = SanitisedStringField('Email *', [
        validators.DataRequired(message="Email is required"),
        validators.Regexp(r'^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$', message="Please enter a valid email address e.g. example@gmail.com")
    ])

    password = PasswordField('Password *', [
        validators.DataRequired(message="Password is required"),
    ])

class ResetPasswordForm(Form):
    email = SanitisedStringField('Email *', [
        validators.DataRequired(message="Email is required"),
        validators.Regexp(r'^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$', message="Please enter a valid email address e.g. example@gmail.com")
    ])

    new_password = PasswordField('New Password *', [
        validators.DataRequired(message="Password is required"),
        validators.Length(min=8, max=128, message="Password must be at least 8-128 characters"),
        validators.Regexp(r'^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)(?=.*[@$!%*?&]).+$', message="Password must include an uppercase, lowercase, number, and special character (@$!%*?&)")
    ])
    
    confirm_password = PasswordField('Confirm Password *', [
        validators.DataRequired(message="Please confirm your password"),
        validators.EqualTo('new_password', message='Passwords must match')
    ])

class RequestSupportForm(Form):
    name = SanitisedStringField('Name', [
        validators.DataRequired(message="Please enter your name"),
        validators.Length(min=2, max=100, message="Name must be between 2-100 characters"),
        validators.Regexp(r'^[A-Za-z\s\'-]+$', message="Name can only contain letters, spaces, hyphens (-), and apostrophes (')")
    ])

    email = SanitisedStringField('Email *', [
        validators.DataRequired(message="Please enter your email"),
        validators.Length(max=254, message="Email cannot exceed 254 characters"),
        validators.Regexp(r'^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$', message="Please enter a valid email address e.g. example@gmail.com")
    ])

    problem = SanitisedTextAreaField("What's The Problem? *", [
        validators.DataRequired(message="Please describe any issues or feedback you may have"),
        validators.Length(min=10, max=1000, message="Problem description must be between 10-1000 characters"),
        validators.Regexp(r'^[^<>]*$', message="Description cannot contain special characters like '<' and '>'"),
    ])

class CreateGroupForm1(Form):
    name = SanitisedStringField('Group Name *', [
        validators.DataRequired(message="Please enter the group name"),
        validators.Length(min=2, max=100, message="Group name must be between 2-100 characters"),
        validators.Regexp(r'^[A-Za-z\s\'-]+$', message="Group name can only contain letters, spaces, hyphens (-), and apostrophes (')")
    ])

    travel_type = SelectField('Travel Type *', [
        validators.DataRequired(message="Please select a travel type")],
        choices=[('', 'Select your travel type'), ('adventurer', 'Adventurer'), ('cultural', 'Cultural'), ('leisure', 'Leisure'), ('backpacker', 'Backpacker'), ('family', 'Family')],
        default='')

    max_participants = IntegerField('Maximum Participants *', [
        validators.DataRequired(message="Please select maximum participants"),
        validators.NumberRange(min=2, max=50, message="Maximum participants must be between 2-50")
    ])
    
    description = SanitisedTextAreaField('Description', [
        validators.Length(max=1000, message="Description cannot exceed 1000 characters"),
        validators.Regexp(r'^[^<>]*$', message="Description cannot contain special characters like '<' and '>'"),
        validators.Optional()
    ])

class CreateGroupForm2(Form):
    agree = BooleanField('I have reviewed the details and agree to the Terms and Conditions', [
        validators.DataRequired(message="You must agree to continue"),
        validators.AnyOf([True], message="You must agree to continue")
    ])

class UpdateRoleForm(Form):
    role = SelectField('Role *', [
        validators.DataRequired(message="Please select a role")],
        choices=[('youth', 'Youth'), ('senior', 'Senior'), ('admin', 'Admin')],
        default='')



# Isaac's Forms
class CreateActivityForm(Form):
    event_name = TextAreaField('Event Name *', [
        validators.DataRequired(message="Please input your event name")])
    
    description = TextAreaField("Description *", [
        validators.DataRequired(message="Please describe your event in detail"),
        validators.Length(min=1, max=2000, message="Character count limit reached: 2000 characters")])
    
    criteria = TextAreaField('Criteria', [
        validators.Optional()])
    
    location = TextAreaField('Location', [
        validators.Optional()])
    
    start_date = DateField('Start Date *', [
        validators.DataRequired(message="Please enter a start date")])
    
    end_date = DateField('End Date *',[
        validators.DataRequired(message="Please enter an end date")])
    
    submit = SubmitField('Submit')



# Siva's Forms
class CreateStoryForm(Form):
    title = StringField('Story Title', [validators.Length(min=1, max=150), validators.DataRequired()])
    date = DateField('Date of Memory', format='%Y-%m-%d')
    description = TextAreaField('Story Description', [validators.Length(min=1, max=500), validators.DataRequired()])

class CommentForm(Form):
    comment_text = StringField('Write a comment...', [validators.Length(min=1, max=500), validators.DataRequired()], render_kw={"placeholder": "Add to the conversation..."})    