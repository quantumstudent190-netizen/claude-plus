"""Gone since 3.6: the talk door is the command talk in the add-on now. The file stays for one version, so that a chat that was open during the update does not fail. It leaves with 3.7."""
import sys
if sys.argv[1:]: print("This old door is gone. To talk: the command talk report, talk question or talk blocked.")
