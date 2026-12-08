def requires_onboarding(player_id):
    """Use the same half split for registration and the lobby roster."""
    return sum(ord(character) for character in str(player_id)) % 2 == 0
