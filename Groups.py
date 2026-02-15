class Group:
    def __init__(self, group_id, owner_id, group_name, travel_type, max_participants, description, participants_count):
        self.__group_id = group_id
        self.__owner_id = owner_id
        self.__group_name = group_name
        self.__travel_type = travel_type
        self.__max_participants = max_participants
        self.__description = description
        self.__participants_count = participants_count

    # Get functions
    def get_group_id(self):
        return self.__group_id
    
    def get_owner_id(self):
        return self.__owner_id
    
    def get_participants_count(self):
        return self.__participants_count

    def get_group_name(self):
        return self.__group_name

    def get_travel_type(self):
        return self.__travel_type

    def get_max_participants(self):
        return self.__max_participants

    def get_description(self):
        return self.__description

    # Set functions
    def set_group_id(self, group_id):
        self.__group_id = group_id

    def set_owner_id(self, owner_id):
        self.__owner_id = owner_id

    def set_participants_count(self, participants_count):
        self.__participants_count = participants_count

    def set_group_name(self, group_name):
        self.__group_name = group_name

    def set_travel_type(self, travel_type):
        self.__travel_type = travel_type

    def set_max_participants(self, max_participants):
        self.__max_participants = max_participants

    def set_description(self, description):
        self.__description = description

    # Other functions for Groups
    def is_owner(self, account_id):
        return self.__owner_id == account_id
    
    def is_full(self):
        return self.__participants_count >= self.__max_participants

    @classmethod
    def from_database_row(cls, row_data):
        """
        Create Group object from database row
        """
        return cls(
            group_id=row_data[0],
            owner_id=row_data[1],
            group_name=row_data[2],
            travel_type=row_data[3],
            max_participants=row_data[4],
            description=row_data[5],
            participants_count=row_data[6]
        )