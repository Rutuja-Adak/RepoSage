
class UserService:
    def validate(self):
        return True

    def save(self):
        self.validate()

class AdminService:
    def validate(self):
        return True

    def save(self):
        self.validate()

def outer_function():
    def inner_function():
        return True

    inner_function()
