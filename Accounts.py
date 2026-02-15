from datetime import date, timedelta
from wtforms.validators import ValidationError

class Account:
    def __init__(
            self, account_id, name, DOB, contact_number, email, password, gender, travel_level, bucket_list, bio, profile_picture, role='youth'):
        self.__account_id = account_id
        self.__name = name
        self.__DOB = DOB
        self.__contact_number = contact_number
        self.__email = email
        self.__password = password
        self.__gender = gender
        self.__travel_level = travel_level
        self.__bucket_list = bucket_list
        self.__bio = bio
        self.__profile_picture = profile_picture
        self.__role = role

    # Get functions
    def get_account_id(self):
        return self.__account_id

    def get_name(self):
        return self.__name

    def get_DOB(self):
        return self.__DOB

    def get_contact_number(self):
        return self.__contact_number

    def get_email(self):
        return self.__email

    def get_password(self):
        return self.__password

    def get_gender(self):
        return self.__gender

    def get_travel_level(self):
        return self.__travel_level

    def get_bucket_list(self):
        return self.__bucket_list

    def get_bio(self):
        return self.__bio

    def get_profile_picture(self):
        return self.__profile_picture
    
    def get_role(self):
        return self.__role

    # Set functions
    def set_account_id(self, account_id):
        self.__account_id = account_id

    def set_name(self, name):
        self.__name = name

    def set_DOB(self, DOB):
        self.__DOB = DOB

    def set_contact_number(self, contact_number):
        self.__contact_number = contact_number

    def set_email(self, email):
        self.__email = email

    def set_password(self, password):
        self.__password = password

    def set_gender(self, gender):
        self.__gender = gender

    def set_travel_level(self, travel_level):
        self.__travel_level = travel_level

    def set_bucket_list(self, bucket_list):
        self.__bucket_list = bucket_list

    def set_bio(self, bio):
        self.__bio = bio

    def set_profile_picture(self, profile_picture):
        self.__profile_picture = profile_picture

    def set_role(self, role):
        self.__role = role

    # Other functions for Accounts
    def get_password_hashed(self):
        """Return hash status for admin"""
        if not self.__password:
            return 'No password'
        
        if '$' in self.__password and len(self.__password) > 60:
            salt = self.__password.split('$')[0]
            return f'{salt[:10]}...'
        
        return 'Password not hashed'

    @staticmethod
    def valid_date(form, field):
        dob = field.data
        if not dob:
            return
        
        today = date.today()

        if dob > today:
            raise ValidationError("Date of birth must be before today. Please enter a valid date")
        
        if dob < today - timedelta(days=120*365):
            raise ValidationError("Date of birth cannot be more than 120 years ago. Please enter a valid date")
    
        age = today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))

        if age < 13:
            raise ValidationError("You must be at least 13 years old to register")

    @classmethod
    def from_database_row(cls, row_data):
        """
        Create Account object from database row
        """
        return cls(
            account_id=row_data[0],
            name=row_data[1],
            DOB=row_data[2],
            contact_number=row_data[3],
            email=row_data[4],
            password=row_data[5],
            gender=row_data[6],
            travel_level=row_data[7],
            bucket_list=row_data[8],
            bio=row_data[9],
            profile_picture=row_data[10],
            role=row_data[12]
        )
