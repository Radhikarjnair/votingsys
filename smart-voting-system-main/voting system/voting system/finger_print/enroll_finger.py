from flask import Blueprint, redirect, url_for
from pyfingerprint.pyfingerprint import PyFingerprint
import time

# Define a Flask Blueprint (optional if you want to separate routes)
fingerprint_bp = Blueprint('fingerprint', __name__)

def enroll_user():
    try:
        # Adjust port according to your system (e.g., 'COM3' on Windows, '/dev/ttyUSB0' on Linux)
        sensor = PyFingerprint('/dev/ttyUSB0', 57600, 0xFFFFFFFF, 0x00000000)

        if not sensor.verifyPassword():
            raise ValueError('The given fingerprint sensor password is wrong!')

    except Exception as e:
        print(f'Fingerprint sensor init failed: {e}')
        return

    print('Waiting for finger...')

    while not sensor.readImage():
        pass

    sensor.convertImage(0x01)

    result = sensor.searchTemplate()
    position_number = result[0]

    if position_number >= 0:
        print(f'Fingerprint already exists at position #{position_number}')
        return

    print('Remove finger...')
    time.sleep(2)

    print('Place same finger again...')
    while not sensor.readImage():
        pass

    sensor.convertImage(0x02)

    if sensor.compareCharacteristics() == 0:
        print('Fingerprints do not match. Try again.')
        return

    sensor.createTemplate()
    position_number = sensor.storeTemplate()

    print(f'Fingerprint enrolled successfully at position #{position_number}')


# Flask route to trigger fingerprint enrollment
@fingerprint_bp.route('/enroll_fingerprint')
def enroll_fingerprint():
    enroll_user()
    return redirect(url_for('index'))
