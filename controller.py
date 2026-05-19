from PyQt5.QtWidgets import QMainWindow, QFileDialog, QLabel
from PyQt5.QtCore import QThread, pyqtSignal

from moviepy.editor import *
from opencv_engine import opencv_engine

from ui.UI import Ui_MainWindow
from video_controller import Video_controller, Csvfile_process

class MainWindow_controller(QMainWindow):
    def __init__(self):
        super().__init__()
        self.ui = Ui_MainWindow()
        self.ui.setupUi(self)
        self.setup_control()
        self.statusbar_control()

    def statusbar_control(self):
        self.status_video_path = QLabel("Video Path : ")
        self.ui.statusbar.addPermanentWidget(self.status_video_path)  # addWidget 使部件顯示在左側

    def setup_control(self):
        self.ui.actionOpen.triggered.connect(self.open_file_and_check)
        self.ui.actionto_csv.triggered.connect(self.save_csv_file)
        self.ui.actionExit.triggered.connect(self.close)

    def open_file_and_check(self):
        filename, _ = QFileDialog.getOpenFileName(self, "Open video file", "./video", "Video Files(*.mp4 *.avi *.MP4)")
        if filename == "":
            return
        
        self.video_path = filename
        video_info = opencv_engine.getvideoinfo(self.video_path)
        self.video_fps = video_info["fps"]

        self.workthread = ThreadTask(self.video_path, self.video_fps)
        self.workthread.video_path_signal.connect(self.update_file)  # 連接信號到槽
        self.workthread.start()

    def save_csv_file(self):
        self.csv_file_process = Csvfile_process(ui=self.ui)
        options = QFileDialog.Options()
        csv_fileName, _ = QFileDialog.getSaveFileName(self, "Save CSV File", "Stride_Length", "CSV Files (*.csv)", options=options)
        if csv_fileName:
            if not csv_fileName.endswith('.csv'):
                csv_fileName += '.csv'

            self.csv_file_process.export_table_to_csv(csv_fileName)

    def update_file(self, fielpath):
        self.video_path = fielpath  # 更新video_path
        self.video_controller = Video_controller(video_path=self.video_path, ui=self.ui)
        self.status_video_path.setText(f"Video Path : {self.video_path}")
        self.ui.button_play.clicked.connect(self.video_controller.play)
        self.ui.button_pause.clicked.connect(self.video_controller.pause)
        self.ui.button_stop.clicked.connect(self.video_controller.stop)
        
        self.ui.object_size_pushButton.clicked.connect(self.video_controller.measure_object_size)
        self.ui.real_size_pushButton.clicked.connect(self.video_controller.check_real_size)

class ThreadTask(QThread):
    video_path_signal = pyqtSignal(str)  # 定義一個攜帶str類型參數的信號

    def __init__(self, ori_filename, ori_fps):
        super(ThreadTask, self).__init__()  # 這裡只需要調用父類的初始化，不需要傳遞其他參數
        self.ori_filename = ori_filename
        self.ori_fps = ori_fps

    def run(self):
        video_path = self.change_fps(self.ori_filename, self.ori_fps)
        self.video_path_signal.emit(video_path)

    def change_fps(self, ori_filename, ori_fps):
        return ori_filename
        # # if round(ori_fps) != (60 or 59):
        # if round(ori_fps) not in [59, 60]:
        #     videoname = ori_filename.split("/")[-1]
        #     resize_file_name = f"./video/resize_{videoname}"
        #     video = VideoFileClip(ori_filename)  # 讀取影片
        #     output = video.resize((1920, 1080))  # 改變尺寸
        #     output.write_videofile(resize_file_name, fps=60, temp_audiofile="temp-audio.m4a", remove_temp=True, codec="libx264", audio_codec="aac")
        #     return resize_file_name
        # else:
        #     return ori_filename