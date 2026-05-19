from opencv_engine import opencv_engine
from PyQt5 import QtCore
from PyQt5.QtCore import QTimer
from PyQt5.QtGui import QImage, QPixmap
from PyQt5.QtWidgets import QHeaderView, QTableWidgetItem, QLabel
import csv

class Video_controller(object):
    def __init__(self, video_path, ui):
        self.video_path = video_path
        self.ui = ui
        self.list_collect_points = []
        self.list_no_conversion_points = []
        self.list_frame_and_noconversion_points = []
        self.proportion_size = 0 # 換算比例尺寸
        self.qpixmap_fix_width = 1280 # 16x9 = 1920x1080 = 1280x720 = 800x450
        self.qpixmap_fix_height = 720
        self.current_frame_no = 0
        self.videoplayer_state = "Pause"
        self.init_video_info()
        self.set_video_player()

        # 用來設定QTableWidget 水平表頭（即列標題）的尺寸調整模式的範例。 這行程式碼確保表格中的列可以自動調整其寬度，以適應表格的整體寬度，從而使每列都平均分配表格的空間。
        self.ui.tableWidget.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)

    def init_video_info(self):
        video_info = opencv_engine.getvideoinfo(self.video_path)
        self.vc = video_info["vc"] # video catch
        self.video_fps = video_info["fps"]
        self.video_total_frame_count = video_info["frame_count"]
        self.video_width = video_info["width"]
        self.video_height = video_info["height"]

        self.ui.slider_videoframe.setRange(0, self.video_total_frame_count - 1)
        self.ui.slider_videoframe.valueChanged.connect(self.getslidervalue)

    def set_video_player(self):
        self.timer=QTimer() # init QTimer
        self.timer.timeout.connect(self.timer_timeout_job) # when timeout, do run one
        self.timer.start(1000 // round(self.video_fps)) # start Timer, here we set '1000ms//Nfps' while timeout one time
        # self.timer.start(1) # but if CPU can not decode as fast as fps, we set 1 (need decode time)

        self.ui.label_videoframe.mousePressEvent = self.mouse_press_event # set_clicked_position 滑鼠點擊事件

        # self.ui.label_videoframe.setFocusPolicy(QtCore.Qt.StrongFocus)  # 允許label接收焦點，確保你的窗口或控件有焦點並且能夠接收鍵盤事件
        # self.ui.label_videoframe.setFocus()  # 給予label焦點，設置控件的焦點，以確保可接收鍵盤輸入
        # self.ui.label_videoframe.keyPressEvent = self.keyboard_press_event # 鍵盤觸發事件

        self.ui.button_clear_points.clicked.connect(self.clear_points)
    
    def set_current_frame_no(self, frame_no):
        self.vc.set(1, frame_no)

    def __get_next_frame(self):
        ret, frame = self.vc.read()
        self.ui.label_framecnt.setText(f"Frame Number : {self.current_frame_no}/{self.video_total_frame_count}")
        self.setslidervalue(self.current_frame_no)
        return frame
    
    def __update_label_frame(self, frame):       
        bytesPerline = 3 * self.video_width
        frame = self.__update_points_onscreen(frame)
        qimg = QImage(frame, self.video_width, self.video_height, bytesPerline, QImage.Format_RGB888).rgbSwapped()
        self.qpixmap = QPixmap.fromImage(qimg)

        if self.qpixmap.width()/16 >= self.qpixmap.height()/9: # like 1600/16 > 90/9, height is shorter, align width
            self.qpixmap = self.qpixmap.scaledToWidth(self.qpixmap_fix_width)
        else: # like 1600/16 < 9000/9, width is shorter, align height
            self.qpixmap = self.qpixmap.scaledToHeight(self.qpixmap_fix_height)
        self.ui.label_videoframe.setPixmap(self.qpixmap)
        # self.ui.label_videoframe.setAlignment(QtCore.Qt.AlignLeft | QtCore.Qt.AlignTop) # up and left
        self.ui.label_videoframe.setAlignment(QtCore.Qt.AlignHCenter | QtCore.Qt.AlignVCenter) # Center

    def play(self):
        self.videoplayer_state = "Play"

    def stop(self):
        self.videoplayer_state = "Stop"

    def pause(self):
        self.videoplayer_state = "Pause"

    def timer_timeout_job(self):
        if (self.videoplayer_state == "Play"):
            if self.current_frame_no >= self.video_total_frame_count - 1:
                self.videoplayer_state = "Stop"
                # self.current_frame_no = 0 # auto replay
                self.set_current_frame_no(self.current_frame_no)
            else:
                self.current_frame_no += 1

        if (self.videoplayer_state == "Stop"):
            self.current_frame_no = 0
            self.set_current_frame_no(self.current_frame_no)

        if (self.videoplayer_state == "Pause"):
            self.current_frame_no = self.current_frame_no
            self.set_current_frame_no(self.current_frame_no)

        frame = self.__get_next_frame()
        self.__update_label_frame(frame)

#############################################################################

    def getslidervalue(self):
        self.current_frame_no = self.ui.slider_videoframe.value()
        self.set_current_frame_no(self.current_frame_no)
        if self.current_frame_no >= self.video_total_frame_count - 1:
                self.videoplayer_state = "Stop"

    def setslidervalue(self, value):
        self.ui.slider_videoframe.setValue(self.current_frame_no)

#############################################################################

    def mouse_press_event(self, event):
        print(f"[show_mouse] x={event.x()}, y={event.y()}, button={event.button()}")
        norm_x = event.x()/self.qpixmap_fix_width
        norm_y = event.y()/self.qpixmap_fix_height
        if event.button() == 2: # right clicked，刪除目前點
            if len(self.list_collect_points) > 0:
                self.list_collect_points.pop(-1)   # 返回上一個點
                self.list_no_conversion_points.pop(-1)
                self.list_frame_and_noconversion_points.pop(-1) # 返回上一個點
                self.__remove_lasttext_tablewidget()
                self.__update_text_show_points()
                self.__update_stride_length() # 
            else:
                self.__clear_text_tablewidget()
                self.__update_stride_length() #   

        elif event.button() == 1: # left clicked
            self.list_collect_points.append((round(norm_x, 2), round(norm_y, 2)))  # 換算過點的xy座標()
            self.list_no_conversion_points.append((event.x()*1.5, event.y()*1.5))  # 未被換算過的點的xy座標，寬高乘上1.5倍(1920*1080)，用來寫入資料表的
            self.list_frame_and_noconversion_points.append((self.current_frame_no, event.x()*1.5, event.y()*1.5)) # current frame + 未被換算過的點的xy座標，寬高乘上1.5倍(用來寫入資料表的)
            stride_lengths_list = self.__update_stride_length()
            self.__update_text_show_points()
            self.__update_text_tablewidget(stride_lengths_list)

    # def keyboard_press_event(self, event):
    #     if event.key() == QtCore.Qt.Key_Delete:  # 檢查是否按下了 Delete 鍵，刪除目前點
    #         if len(self.list_collect_points) > 0:
    #             self.list_collect_points.pop(-1)   # 返回上一個點
    #             self.list_frame_and_noconversion_points.pop(-1) # 返回上一個點
    #             self.__remove_lasttext_tablewidget()
    #             self.__update_text_show_points()
    #         else:
    #             self.__clear_text_tablewidget()
    #     event.accept()

    def __update_text_show_points(self):
        msg_title = "Current Points :"
        if len(self.list_no_conversion_points) > 0:
            for ele in self.list_no_conversion_points:
                msg = f"{msg_title} {ele[0], ele[1]}"
            self.ui.statusbar.showMessage(msg)
        else:
            self.ui.statusbar.showMessage(msg_title)

    def clear_points(self):
        self.list_collect_points = [] # 點的xy座標
        self.list_no_conversion_points = [] # 未被換算過的點的xy座標，寬高乘上1.5倍(用來寫入資料表的)
        self.list_frame_and_noconversion_points = [] # current frame + 未被換算過的點的xy座標，寬高乘上1.5倍(用來寫入資料表的)
        self.__clear_text_tablewidget()
        self.__update_text_show_points()

    def __update_points_onscreen(self, frame):

        if len(self.list_collect_points) == 0:
            pass
        else:
            frame = opencv_engine.draw_point(frame, point=self.list_collect_points[0], color=(0,0,255))
            for idx in range(1, len(self.list_collect_points)):
                frame = opencv_engine.draw_point(frame, point=self.list_collect_points[idx], color = (0, 0, 255))
                frame = opencv_engine.draw_line(frame, start_point=self.list_collect_points[idx-1], end_point=self.list_collect_points[idx], color=(0,255,0))
        
        return frame
    
################################ frame、座標資料表 ###################################

    def __update_text_tablewidget(self, sl_list): # sl_list放入計算出的stride_lengths_list
        # 設置行數為數據列表的長度
        self.ui.tableWidget.setRowCount(len(self.list_frame_and_noconversion_points)) # current frame + 未被換算過的點的xy座標

        # 清空現有數據
        self.ui.tableWidget.clearContents()
        
        # step、frame、x、y
        for index, data in enumerate(self.list_frame_and_noconversion_points):
            # 創建 QTableWidgetItem，將數據轉化為字符串形式
            step_item = QTableWidgetItem(str(index + 1))
            frame_item = QTableWidgetItem(str(data[0]))
            x_item = QTableWidgetItem(str(data[1]))
            y_item = QTableWidgetItem(str(data[2]))

            # 置中
            step_item.setTextAlignment(QtCore.Qt.AlignCenter)
            frame_item.setTextAlignment(QtCore.Qt.AlignCenter)
            x_item.setTextAlignment(QtCore.Qt.AlignCenter)
            y_item.setTextAlignment(QtCore.Qt.AlignCenter)
            
            # 將表格項目添加到對應的行和列
            self.ui.tableWidget.setItem(index, 0, step_item)
            self.ui.tableWidget.setItem(index, 1, frame_item)
            self.ui.tableWidget.setItem(index, 2, x_item)
            self.ui.tableWidget.setItem(index, 3, y_item)

        # 圖片步幅
        for sl_index, sl in enumerate(sl_list): 
            stride_len = f"{sl:.2f}"
            sl_item = QTableWidgetItem(stride_len)
            sl_item.setTextAlignment(QtCore.Qt.AlignCenter)
            self.ui.tableWidget.setItem(sl_index+1, 4, sl_item)

        # 真實步幅
        for real_sl_index, real_sl in enumerate(sl_list):
            real_sl = real_sl * self.proportion_size # 乘上換算比例
            real_stride_len = f"{real_sl:.2f}"
            real_sl_item = QTableWidgetItem(real_stride_len)
            real_sl_item.setTextAlignment(QtCore.Qt.AlignCenter)
            self.ui.tableWidget.setItem(real_sl_index+1, 5, real_sl_item)

    def __clear_text_tablewidget(self):   # 清除整個tablewidget
        self.list_frame_and_noconversion_points = []
        self.list_collect_points = []
        self.list_no_conversion_points = [] #
        self.ui.tableWidget.clearContents()
        self.ui.tableWidget.setRowCount(0)

    def __remove_lasttext_tablewidget(self):    # 清除最後一行
        row_count = self.ui.tableWidget.rowCount()
        if row_count > 0:
            self.ui.tableWidget.removeRow(row_count - 1)

################################ 步幅、步頻、速度 ###################################

    def cal_stride_length(self, point1, point2): # 計算步幅
        return ((point1[0]-point2[0])**2+(point1[1]-point2[1])**2)**0.5
    
    def __update_stride_length(self): # 更新步幅到資料表
        stride_lengths = []
        for i in range(len(self.list_no_conversion_points) - 1):
            dist = self.cal_stride_length(self.list_no_conversion_points[i], self.list_no_conversion_points[i+1])
            stride_lengths.append(dist)
        # if len(stride_lengths) > 0:
        #     stride_length = f"Stride Length : {dist:.2f}"
        #     # self.status_stride_length.setText(stride_length)
        # else:
        #     # self.status_stride_length.setText("Stride Length :")
        #     pass

        return stride_lengths
    
    def measure_object_size(self): # 計算影像參照物尺寸
        print(self.list_no_conversion_points)
        print(self.list_collect_points)
        if len(self.list_no_conversion_points) == 2:
            object_size = self.list_no_conversion_points[1][0] - self.list_no_conversion_points[0][0]
            self.ui.object_size_lineEdit.setText(str(abs(object_size)))
            self.__clear_text_tablewidget()
        else:
            self.__clear_text_tablewidget()
            self.ui.object_size_lineEdit.setText("")

    def check_real_size(self, object_size): # 換算比例
        object_size = self.ui.object_size_lineEdit.text() # 影像尺寸
        real_size = self.ui.real_size_lineEdit.text() # 真實尺寸
        if (object_size and real_size) != "":
            real_size = float(real_size) / 100 # 換算公尺
            self.proportion_size = float(real_size) / float(object_size) # 換算比例 (pixel/m)
            self.proportion_size = round(self.proportion_size, 4)
            self.ui.proportion_lineEdit.setText(str(self.proportion_size))
        else:
            self.ui.proportion_lineEdit.setText("")

################################ 步幅table export to csv ###################################
    
class Csvfile_process:
    def __init__(self, ui):
        self.ui = ui

    def export_table_to_csv(self, output_csvfile):
        with open (output_csvfile, 'w', newline='', encoding='Big5') as file:
            writer = csv.writer(file)
            headers = [self.ui.tableWidget.horizontalHeaderItem(i).text() for i in range(self.ui.tableWidget.columnCount())]
            writer.writerow(headers)
            for row in range(self.ui.tableWidget.rowCount()):
                row_data = [self.ui.tableWidget.item(row, col).text() if self.ui.tableWidget.item(row, col) else '' for col in range(self.ui.tableWidget.columnCount())]
                writer.writerow(row_data)