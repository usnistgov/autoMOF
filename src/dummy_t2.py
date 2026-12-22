class dummy_t2():
  def __init__(self):
    self.word = "Test"
    self.sim = True

  def disable_channel(self, channel):
    print("Disabled channel")
    pass

  def enable_channel(self, channel):
    print("Enabled Channel")
    pass

  def write_temp_word(self, channel, a, b):
    print("Written temp word")
    pass

  def get_temp(self, channel):
    print("Gotten temp")
    return 123.0

  def set_temp(self, channel, temp):
    print("Set temp")
    pass