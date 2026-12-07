# main_gui.py
import sys, os, time
from PyQt5.QtWidgets import (
    QApplication, QWidget, QLabel, QPushButton, QLineEdit, QTextEdit, QFileDialog,
    QVBoxLayout, QHBoxLayout, QMessageBox, QComboBox, QCheckBox, QInputDialog,
    QGroupBox, QFrame
)
from PyQt5.QtGui import QPixmap
from PyQt5.QtCore import Qt
import stego_backend

class CyberStegoGUI(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle('🔒 StegoVault - Plausible Deniability Steganography')
        self.resize(1200, 800)
        self.setStyleSheet("""
            QWidget {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #0f2027, stop:0.5 #203a43, stop:1 #2c5364);
                color: #e0f7fa; font-family: Consolas;
            }
            QLabel { font-size: 14px; }
            QPushButton {
                background-color: #00e5ff; color: #000; border-radius: 10px;
                padding: 8px 14px; font-weight: bold;
            }
            QPushButton:hover { background-color: #1de9b6; }
            QLineEdit, QTextEdit, QComboBox {
                background-color: rgba(0,0,0,0.6); border: 1px solid #00e5ff;
                border-radius: 6px; color: #00ffff; padding: 6px;
            }
            QGroupBox {
                border: 1px solid #00e5ff; border-radius: 8px; margin-top: 10px;
                font-size: 14px; font-weight: bold; color: #00e5ff;
            }
            QGroupBox::title { subcontrol-origin: margin; subcontrol-position: top center; padding: 0 10px; }
        """)

        self.input_image = None
        self.output_image = None
        self.decoy_selected_file = None
        self.real_selected_file = None
        self.init_ui()

    def init_ui(self):
        main_layout = QHBoxLayout()
        # Left Pane (Image and Info)
        left_pane = QVBoxLayout()
        self.img_label = QLabel('Load an Image to Begin')
        self.img_label.setAlignment(Qt.AlignCenter)
        self.img_label.setFixedSize(480, 480)
        self.img_label.setStyleSheet("border: 2px solid #00e5ff; background-color: rgba(0,0,0,0.4); border-radius: 12px;")
        left_pane.addWidget(self.img_label)
        
        h1 = QHBoxLayout()
        self.load_btn = QPushButton('📂 Load Cover Image')
        self.load_btn.clicked.connect(self.load_image)
        h1.addWidget(self.load_btn)
        self.save_btn = QPushButton('💾 Set Output Path')
        self.save_btn.clicked.connect(self.set_output)
        h1.addWidget(self.save_btn)
        left_pane.addLayout(h1)
        
        self.cap_label = QLabel('Capacity: -')
        self.det_label = QLabel('Detector Score: -')
        left_pane.addWidget(self.cap_label)
        left_pane.addWidget(self.det_label)
        
        self.status = QLabel('✅ Ready')
        left_pane.addWidget(self.status)
        
        left_pane.addStretch()
        main_layout.addLayout(left_pane)

        # Right Pane (Controls)
        right_pane = QVBoxLayout()

        # Plausible Deniability Toggle
        self.pd_checkbox = QCheckBox("🕵️ Enable Plausible Deniability Mode")
        self.pd_checkbox.toggled.connect(self.toggle_pd_mode)
        right_pane.addWidget(self.pd_checkbox)

        # Decoy Payload GroupBox
        self.decoy_group = QGroupBox("DECOY PAYLOAD (Public)")
        decoy_layout = QVBoxLayout()
        self.decoy_mode_combo = QComboBox()
        self.decoy_mode_combo.addItems(['Text', 'File'])
        decoy_layout.addWidget(self.decoy_mode_combo)
        self.decoy_msg_edit = QTextEdit()
        self.decoy_msg_edit.setPlaceholderText("Enter harmless decoy message...")
        decoy_layout.addWidget(self.decoy_msg_edit)
        # Decoy File Widgets
        self.decoy_file_widgets = self.create_file_widgets('decoy')
        decoy_layout.addLayout(self.decoy_file_widgets['layout'])
        self.decoy_pw_edit = QLineEdit()
        self.decoy_pw_edit.setPlaceholderText("Decoy Password (give this one away)")
        self.decoy_pw_edit.setEchoMode(QLineEdit.Password)
        decoy_layout.addWidget(self.decoy_pw_edit)
        self.decoy_group.setLayout(decoy_layout)
        right_pane.addWidget(self.decoy_group)

        # Real Payload GroupBox
        self.real_group = QGroupBox("REAL SECRET PAYLOAD (Hidden)")
        real_layout = QVBoxLayout()
        self.real_mode_combo = QComboBox()
        self.real_mode_combo.addItems(['Text', 'File'])
        real_layout.addWidget(self.real_mode_combo)
        self.real_msg_edit = QTextEdit()
        self.real_msg_edit.setPlaceholderText("Enter your REAL secret message...")
        real_layout.addWidget(self.real_msg_edit)
        # Real File Widgets
        self.real_file_widgets = self.create_file_widgets('real')
        real_layout.addLayout(self.real_file_widgets['layout'])
        self.real_pw_edit = QLineEdit()
        self.real_pw_edit.setPlaceholderText("REAL Secret Password (keep this safe)")
        self.real_pw_edit.setEchoMode(QLineEdit.Password)
        real_layout.addWidget(self.real_pw_edit)
        self.real_group.setLayout(real_layout)
        right_pane.addWidget(self.real_group)
        
        # Connect mode combos to toggle text/file widgets
        self.decoy_mode_combo.currentTextChanged.connect(lambda: self.toggle_mode_widgets(self.decoy_mode_combo.currentText(), self.decoy_msg_edit, self.decoy_file_widgets))
        self.real_mode_combo.currentTextChanged.connect(lambda: self.toggle_mode_widgets(self.real_mode_combo.currentText(), self.real_msg_edit, self.real_file_widgets))
        
        # General Options
        self.compress_cb = QCheckBox('Compress Payloads (Recommended)')
        self.compress_cb.setChecked(True)
        right_pane.addWidget(self.compress_cb)

        # Action Buttons
        btn_h = QHBoxLayout()
        self.encode_btn = QPushButton('🚀 Encode')
        self.encode_btn.clicked.connect(self.do_encode)
        self.decode_btn = QPushButton('🕵️ Decode')
        self.decode_btn.clicked.connect(self.do_decode)
        btn_h.addWidget(self.encode_btn)
        btn_h.addWidget(self.decode_btn)
        right_pane.addLayout(btn_h)

        main_layout.addLayout(right_pane)
        self.setLayout(main_layout)
        self.toggle_pd_mode(False) # Start in simple mode

    def create_file_widgets(self, type):
        layout = QHBoxLayout()
        label = QLabel('No file selected')
        button = QPushButton('📑 Choose File')
        if type == 'decoy':
            button.clicked.connect(lambda: self.choose_file('decoy'))
        else:
            button.clicked.connect(lambda: self.choose_file('real'))
        layout.addWidget(label)
        layout.addWidget(button)
        return {'layout': layout, 'label': label, 'button': button}

    def toggle_pd_mode(self, checked):
        self.decoy_group.setVisible(checked)
        # In simple mode, the 'real' group acts as the only input group
        self.real_group.setTitle("SECRET PAYLOAD" if not checked else "REAL SECRET PAYLOAD (Hidden)")

    def toggle_mode_widgets(self, mode, text_edit, file_widgets):
        is_text = mode == 'Text'
        text_edit.setVisible(is_text)
        file_widgets['label'].setVisible(not is_text)
        file_widgets['button'].setVisible(not is_text)
    
    def choose_file(self, type):
        path, _ = QFileDialog.getOpenFileName(self, f'Choose {type} file to embed', '')
        if path:
            if type == 'decoy':
                self.decoy_selected_file = path
                self.decoy_file_widgets['label'].setText(os.path.basename(path))
            else:
                self.real_selected_file = path
                self.real_file_widgets['label'].setText(os.path.basename(path))

    def load_image(self):
        path, _ = QFileDialog.getOpenFileName(self, 'Open image', '', 'Images (*.png *.bmp *.jpg *.jpeg)')
        if not path: return
        self.input_image = path
        pix = QPixmap(path)
        self.img_label.setPixmap(pix.scaled(self.img_label.size(), Qt.KeepAspectRatio))
        info = stego_backend.get_image_info(path)
        self.cap_label.setText(f"Total Capacity: {info['capacity_bits'] / 8 / 1024:.2f} KB")
        self.det_label.setText(f"LSB Noise: {info['lsb_score']:.3f} | Entropy: {info['entropy']:.2f}")

    def set_output(self):
        path, _ = QFileDialog.getSaveFileName(self, 'Save encoded image', '', 'PNG Image (*.png)')
        if path:
            self.output_image = path if path.lower().endswith('.png') else path + '.png'
            self.status.setText(f'Output set to: {os.path.basename(self.output_image)}')

    # In main_gui.py

    def do_encode(self):
        if not self.input_image or not self.output_image:
            QMessageBox.warning(self, 'Error', 'Load input image and set output path first.')
            return

        QApplication.setOverrideCursor(Qt.WaitCursor)
        self.status.setText('Encoding in progress...')
        try:
            if self.pd_checkbox.isChecked():
                # Plausible Deniability Mode
                result = stego_backend.encode_plausible_deniability(
                    self.input_image, self.output_image, self.compress_cb.isChecked(),
                    self.decoy_mode_combo.currentText(), self.decoy_msg_edit.toPlainText(),
                    self.decoy_selected_file, self.decoy_pw_edit.text(),
                    self.real_mode_combo.currentText(), self.real_msg_edit.toPlainText(),
                    self.real_selected_file, self.real_pw_edit.text()
                )
            else:
                # Simple (Legacy) Mode
                result = stego_backend.encode_plausible_deniability(
                    self.input_image, self.output_image, self.compress_cb.isChecked(),
                    decoy_mode=self.real_mode_combo.currentText(), decoy_text=self.real_msg_edit.toPlainText(),
                    decoy_file=self.real_selected_file, decoy_pass=self.real_pw_edit.text(),
                    real_mode="Text", real_text="dummy", real_file=None, real_pass=hashlib.sha256(os.urandom(16)).hexdigest()
                )
            
            sha256 = result['sha256']
            
            # --- START OF NEW CODE ---
            # Create the hash file path
            hash_file_path = self.output_image + '.sha256'
            with open(hash_file_path, 'w') as f:
                f.write(sha256)
            # --- END OF NEW CODE ---
            
            # Updated success message
            success_msg = (f'Image encoded successfully!\n'
                           f'SHA256: {sha256}\n\n'
                           f'✅ Integrity file saved to:\n{os.path.basename(hash_file_path)}')
            
            QMessageBox.information(self, 'Success', success_msg)
            
        except Exception as e:
            QMessageBox.critical(self, 'Encoding Failed', str(e))
        finally:
            QApplication.restoreOverrideCursor()
            self.status.setText('✅ Ready')

    # In main_gui.py

    def do_decode(self):
        img_path, _ = QFileDialog.getOpenFileName(self, 'Open encoded image', '', 'Images (*.png)')
        if not img_path: return

        password, ok = QInputDialog.getText(self, 'Password Required', 'Enter password:', QLineEdit.Password)
        if not ok or not password: return

        expected_hash = None
        
        # --- START OF MODIFIED LOGIC ---
        # Ask the user if they want to perform an integrity check
        reply = QMessageBox.question(self, 'Integrity Check',
                                     'Do you want to provide a .sha256 file to verify the image integrity?',
                                     QMessageBox.Yes | QMessageBox.No, QMessageBox.No)

        if reply == QMessageBox.Yes:
            # If yes, open a file dialog for the user to select the hash file
            hash_path, _ = QFileDialog.getOpenFileName(self, 'Select .sha256 Integrity File', '', 'SHA256 Files (*.sha256);;All Files (*)')
            
            if hash_path:
                try:
                    with open(hash_path, 'r') as f:
                        expected_hash = f.read().strip()
                    self.status.setText('Found integrity file. Verifying...')
                except Exception as e:
                    QMessageBox.warning(self, 'Hash File Error', f'Could not read the selected hash file: {e}')
                    # Set hash to None if file is unreadable, so the check is just skipped
                    expected_hash = None
        # --- END OF MODIFIED LOGIC ---

        QApplication.setOverrideCursor(Qt.WaitCursor)
        self.status.setText('Decoding...')
        try:
            # The backend call remains the same, passing the manually loaded hash
            result = stego_backend.decode_image(img_path, password, expected_hash=expected_hash)
            
            payload_type = result['payload_type']
            parsed = result['parsed_data']
            integrity_ok = result['integrity_ok']
            
            msg = f"✅ Success! Found a '{payload_type}' payload.\n"

            # This messaging logic still works perfectly
            if expected_hash:
                if integrity_ok:
                    msg += "File Integrity: ✅ OK (Image matches the provided hash)\n\n"
                else:
                    msg += "File Integrity: ❌ FAILED! (Image has been tampered with!)\n\n"
            else:
                msg += "File Integrity: ⚠️ Not Checked (No .sha256 file was provided)\n\n"

            if parsed['is_file']:
                fname = parsed['filename']
                content = parsed['content']
                save_path, _ = QFileDialog.getSaveFileName(self, 'Save Decoded File', fname)
                if save_path:
                    with open(save_path, 'wb') as f: f.write(content)
                    msg += f"Saved file: {os.path.basename(save_path)}"
            else:
                decoded_text = parsed['text']
                msg += f"Decoded Text:\n---\n{decoded_text}"
            
            QMessageBox.information(self, 'Decoding Complete', msg)

        except Exception as e:
            QMessageBox.critical(self, 'Decoding Failed', str(e))
        finally:
            QApplication.restoreOverrideCursor()
            self.status.setText('✅ Ready')

if __name__ == '__main__':
    app = QApplication(sys.argv)
    w = CyberStegoGUI()
    w.show()
    sys.exit(app.exec_())