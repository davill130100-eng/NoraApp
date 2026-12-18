def is_user_or_staff(user):
    '''
    Valida si el usuario es admin o staff
    '''
    return user.is_active and (user.is_staff or user.is_superuser)