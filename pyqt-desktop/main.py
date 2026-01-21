import sys
import os
import csv
import shutil
import sqlite3
from datetime import datetime
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QTableWidget, QTableWidgetItem, QLineEdit, QPushButton, QFormLayout,
    QMessageBox, QLabel, QStatusBar, QFileDialog,
    QHeaderView  # 修正：QHeaderView属于QtWidgets
)
from PyQt6.QtCore import Qt, QTimer  # 移除错误的QHeaderView导入
from PyQt6.QtGui import QFont, QPalette, QColor

# ===================== 工具函数（复用逻辑） =====================
def get_db_connection():
    """获取数据库连接（复用连接逻辑，避免重复代码）"""
    try:
        conn = sqlite3.connect('info_manage.db')
        # 设置行工厂，方便通过列名获取数据
        conn.row_factory = sqlite3.Row
        return conn
    except Exception as e:
        QMessageBox.critical(None, "数据库错误", f"连接失败：{str(e)}")
        return None

def backup_database():
    """备份数据库文件（生成带时间戳的备份文件）"""
    try:
        if os.path.exists('info_manage.db'):
            backup_dir = 'db_backup'
            if not os.path.exists(backup_dir):
                os.makedirs(backup_dir)
            # 生成时间戳文件名
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            backup_path = f"{backup_dir}/info_manage_{timestamp}.db"
            shutil.copy2('info_manage.db', backup_path)
            return True, f"备份成功：{backup_path}"
        else:
            return False, "数据库文件不存在，无需备份"
    except Exception as e:
        return False, f"备份失败：{str(e)}"

def export_to_csv(data, save_path):
    """将数据导出为CSV文件"""
    try:
        with open(save_path, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            # 写入表头
            writer.writerow(['ID', '用户名', '手机号', '创建时间'])
            # 写入数据（补充创建时间，若无则填默认值）
            for row in data:
                writer.writerow([row[0], row[1], row[2], row[3] if len(row)>=4 else '未知'])
        return True, f"导出成功：{save_path}"
    except Exception as e:
        return False, f"导出失败：{str(e)}"

def validate_phone(phone):
    """强化手机号校验：11位数字，以1开头"""
    if not phone.isdigit() or len(phone) != 11:
        return False, "手机号必须是11位数字！"
    if not phone.startswith('1'):
        return False, "手机号必须以1开头！"
    return True, "校验通过"

# ===================== 主窗口类 =====================
class InfoManageWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        # 基础配置
        self.setWindowTitle("桌面版信息管控系统 v1.1")
        self.resize(1000, 700)
        self.setMinimumSize(800, 600)  # 设置最小窗口尺寸

        # 初始化数据库（新增创建时间字段）
        self.init_database()

        # 中心控件和主布局
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(20, 20, 20, 10)
        main_layout.setSpacing(15)

        # ========== 1. 搜索区域 ==========
        search_widget = QWidget()
        search_layout = QHBoxLayout(search_widget)
        search_layout.setContentsMargins(0, 0, 0, 0)
        
        # 搜索标签和输入框
        search_layout.addWidget(QLabel("快速搜索："))
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("按用户名/手机号模糊搜索")
        self.search_input.setFixedWidth(300)
        
        # 搜索按钮
        search_btn = QPushButton("搜索")
        search_btn.setStyleSheet(self.get_btn_style("primary"))
        search_btn.clicked.connect(self.search_data)
        
        # 重置搜索按钮
        reset_search_btn = QPushButton("重置搜索")
        reset_search_btn.setStyleSheet(self.get_btn_style("default"))
        reset_search_btn.clicked.connect(self.reset_search)
        
        search_layout.addWidget(self.search_input)
        search_layout.addWidget(search_btn)
        search_layout.addWidget(reset_search_btn)
        search_layout.addStretch()  # 右侧留白
        main_layout.addWidget(search_widget)

        # ========== 2. 录入/修改区域 ==========
        edit_widget = QWidget()
        edit_layout = QHBoxLayout(edit_widget)
        edit_layout.setContentsMargins(0, 0, 0, 0)
        
        # 表单布局
        form_layout = QFormLayout()
        form_layout.setSpacing(10)
        form_layout.setLabelAlignment(Qt.AlignmentFlag.AlignRight)
        
        # 输入框（支持修改，所以用统一命名）
        self.id_input = QLineEdit()
        self.id_input.setPlaceholderText("ID（修改时自动填充）")
        self.id_input.setReadOnly(True)  # ID只读，避免手动修改
        self.username_input = QLineEdit()
        self.username_input.setPlaceholderText("请输入用户名（必填）")
        self.phone_input = QLineEdit()
        self.phone_input.setPlaceholderText("请输入11位手机号（必填）")
        
        form_layout.addRow("ID：", self.id_input)
        form_layout.addRow("用户名：", self.username_input)
        form_layout.addRow("手机号：", self.phone_input)
        
        # 按钮组
        btn_layout = QVBoxLayout()
        btn_layout.setSpacing(8)
        
        # 提交按钮
        self.submit_btn = QPushButton("新增数据")
        self.submit_btn.setStyleSheet(self.get_btn_style("primary"))
        self.submit_btn.clicked.connect(self.submit_data)
        
        # 修改按钮
        self.update_btn = QPushButton("修改选中行")
        self.update_btn.setStyleSheet(self.get_btn_style("warning"))
        self.update_btn.clicked.connect(self.update_data)
        self.update_btn.setEnabled(False)  # 初始禁用
        
        # 重置表单按钮
        reset_form_btn = QPushButton("重置表单")
        reset_form_btn.setStyleSheet(self.get_btn_style("default"))
        reset_form_btn.clicked.connect(self.reset_form)
        
        btn_layout.addWidget(self.submit_btn)
        btn_layout.addWidget(self.update_btn)
        btn_layout.addWidget(reset_form_btn)
        
        edit_layout.addLayout(form_layout)
        edit_layout.addLayout(btn_layout)
        edit_layout.addStretch()
        main_layout.addWidget(edit_widget)

        # ========== 3. 表格操作区域 ==========
        op_widget = QWidget()
        op_layout = QHBoxLayout(op_widget)
        op_layout.setContentsMargins(0, 0, 0, 0)
        
        # 单行删除
        del_single_btn = QPushButton("删除选中行")
        del_single_btn.setStyleSheet(self.get_btn_style("danger"))
        del_single_btn.clicked.connect(self.delete_single_row)
        
        # 批量删除
        del_batch_btn = QPushButton("批量删除选中行")
        del_batch_btn.setStyleSheet(self.get_btn_style("danger"))
        del_batch_btn.clicked.connect(self.delete_batch_rows)
        
        # 清空所有数据
        clear_all_btn = QPushButton("清空所有数据")
        clear_all_btn.setStyleSheet(self.get_btn_style("danger"))
        clear_all_btn.clicked.connect(self.clear_all_data)
        
        # 导出CSV
        export_btn = QPushButton("导出为CSV")
        export_btn.setStyleSheet(self.get_btn_style("success"))
        export_btn.clicked.connect(self.export_data)
        
        # 备份数据库
        backup_btn = QPushButton("备份数据库")
        backup_btn.setStyleSheet(self.get_btn_style("success"))
        backup_btn.clicked.connect(self.backup_db)
        
        op_layout.addWidget(del_single_btn)
        op_layout.addWidget(del_batch_btn)
        op_layout.addWidget(clear_all_btn)
        op_layout.addWidget(export_btn)
        op_layout.addWidget(backup_btn)
        op_layout.addStretch()
        main_layout.addWidget(op_widget)

        # ========== 4. 数据表格区域 ==========
        self.table = QTableWidget()
        self.table.setColumnCount(4)  # 新增创建时间列
        self.table.setHorizontalHeaderLabels(["ID", "用户名", "手机号", "创建时间"])
        # 表格样式优化
        self.table.setAlternatingRowColors(True)  # 隔行变色
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QTableWidget.SelectionMode.ExtendedSelection)  # 支持多选
        # 列宽自适应（修复后：QHeaderView正确导入，ResizeMode引用正常）
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Fixed)
        self.table.setColumnWidth(0, 80)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        # 绑定表格事件
        self.table.itemSelectionChanged.connect(self.on_table_select)
        self.table.doubleClicked.connect(self.on_table_double_click)
        main_layout.addWidget(self.table)

        # ========== 5. 状态栏 ==========
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("系统就绪 - 未选中任何数据", 0)

        # 加载初始数据
        self.load_data_to_table()

    # ========== 样式相关 ==========
    def get_btn_style(self, type_):
        """统一按钮样式"""
        styles = {
            "primary": "background-color: #409EFF; color: white; border: none; padding: 8px 16px; border-radius: 4px;",
            "warning": "background-color: #E6A23C; color: white; border: none; padding: 8px 16px; border-radius: 4px;",
            "danger": "background-color: #F56C6C; color: white; border: none; padding: 8px 16px; border-radius: 4px;",
            "success": "background-color: #67C23A; color: white; border: none; padding: 8px 16px; border-radius: 4px;",
            "default": "background-color: #909399; color: white; border: none; padding: 8px 16px; border-radius: 4px;"
        }
        return styles.get(type_, styles["default"])

    # ========== 数据库初始化（新增创建时间字段） ==========
    def init_database(self):
        conn = get_db_connection()
        if not conn:
            return
        try:
            cursor = conn.cursor()
            # 新增create_time字段，默认值为当前时间
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS user_info (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT NOT NULL,
                    phone TEXT NOT NULL,
                    create_time TEXT DEFAULT (datetime('now', 'localtime'))
                )
            ''')
            conn.commit()
            self.status_bar.showMessage("数据库初始化成功", 3000)
        except Exception as e:
            QMessageBox.critical(self, "错误", f"数据库初始化失败：{str(e)}")
        finally:
            conn.close()

    # ========== 数据加载/刷新 ==========
    def load_data_to_table(self, search_key=""):
        """加载数据到表格，支持搜索关键词"""
        conn = get_db_connection()
        if not conn:
            return
        try:
            cursor = conn.cursor()
            if search_key:
                # 模糊搜索用户名或手机号
                cursor.execute('''
                    SELECT id, username, phone, create_time 
                    FROM user_info 
                    WHERE username LIKE ? OR phone LIKE ? 
                    ORDER BY id DESC
                ''', (f'%{search_key}%', f'%{search_key}%'))
            else:
                # 无搜索时加载所有数据
                cursor.execute('''
                    SELECT id, username, phone, create_time 
                    FROM user_info 
                    ORDER BY id DESC
                ''')
            all_data = cursor.fetchall()
            
            # 清空表格
            self.table.setRowCount(0)
            # 填充数据
            for row_idx, row in enumerate(all_data):
                self.table.insertRow(row_idx)
                # 填充每一列
                self.table.setItem(row_idx, 0, QTableWidgetItem(str(row['id'])))
                self.table.setItem(row_idx, 1, QTableWidgetItem(row['username']))
                self.table.setItem(row_idx, 2, QTableWidgetItem(row['phone']))
                self.table.setItem(row_idx, 3, QTableWidgetItem(row['create_time']))
                # 内容居中
                for col_idx in range(4):
                    self.table.item(row_idx, col_idx).setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            
            self.status_bar.showMessage(f"加载完成，共{len(all_data)}条数据", 3000)
        except Exception as e:
            QMessageBox.critical(self, "错误", f"加载数据失败：{str(e)}")
        finally:
            conn.close()

    # ========== 搜索/重置搜索 ==========
    def search_data(self):
        """模糊搜索数据"""
        search_key = self.search_input.text().strip()
        self.load_data_to_table(search_key)
        self.status_bar.showMessage(f"搜索关键词：{search_key}", 3000)

    def reset_search(self):
        """重置搜索框，加载所有数据"""
        self.search_input.clear()
        self.load_data_to_table()

    # ========== 新增数据 ==========
    def submit_data(self):
        """新增数据"""
        username = self.username_input.text().strip()
        phone = self.phone_input.text().strip()
        
        # 基础校验
        if not username:
            QMessageBox.warning(self, "提示", "用户名不能为空！")
            self.username_input.setFocus()
            return
        # 强化手机号校验
        is_valid, msg = validate_phone(phone)
        if not is_valid:
            QMessageBox.warning(self, "提示", msg)
            self.phone_input.setFocus()
            return
        
        conn = get_db_connection()
        if not conn:
            return
        try:
            cursor = conn.cursor()
            cursor.execute(
                'INSERT INTO user_info (username, phone) VALUES (?, ?)',
                (username, phone)
            )
            conn.commit()
            QMessageBox.information(self, "成功", "数据新增成功！")
            # 重置表单+刷新表格
            self.reset_form()
            self.load_data_to_table()
            self.status_bar.showMessage("新增数据成功", 3000)
        except Exception as e:
            QMessageBox.critical(self, "错误", f"新增数据失败：{str(e)}")
        finally:
            conn.close()

    # ========== 修改数据 ==========
    def update_data(self):
        """修改选中行数据"""
        row_id = self.id_input.text().strip()
        if not row_id:
            QMessageBox.warning(self, "提示", "请先选中要修改的行！")
            return
        
        username = self.username_input.text().strip()
        phone = self.phone_input.text().strip()
        # 校验
        if not username:
            QMessageBox.warning(self, "提示", "用户名不能为空！")
            return
        is_valid, msg = validate_phone(phone)
        if not is_valid:
            QMessageBox.warning(self, "提示", msg)
            return
        
        # 二次确认
        if not QMessageBox.question(self, "确认", "确定要修改这条数据吗？", 
                                   QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No):
            return
        
        conn = get_db_connection()
        if not conn:
            return
        try:
            cursor = conn.cursor()
            cursor.execute(
                'UPDATE user_info SET username=?, phone=? WHERE id=?',
                (username, phone, row_id)
            )
            if cursor.rowcount == 0:
                QMessageBox.warning(self, "提示", "未找到该ID的数据，修改失败！")
                return
            conn.commit()
            QMessageBox.information(self, "成功", "数据修改成功！")
            # 重置表单+刷新表格
            self.reset_form()
            self.load_data_to_table()
            self.status_bar.showMessage("修改数据成功", 3000)
        except Exception as e:
            QMessageBox.critical(self, "错误", f"修改数据失败：{str(e)}")
        finally:
            conn.close()

    # ========== 删除数据（单行/批量/清空） ==========
    def delete_single_row(self):
        """删除选中的单行数据"""
        selected_rows = self.table.selectionModel().selectedRows()
        if not selected_rows:
            QMessageBox.warning(self, "提示", "请先选中要删除的行！")
            return
        
        # 获取选中行ID
        row_idx = selected_rows[0].row()
        row_id = self.table.item(row_idx, 0).text()
        
        # 二次确认
        if not QMessageBox.question(self, "确认", f"确定要删除ID为{row_id}的数据吗？",
                                   QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No):
            return
        
        conn = get_db_connection()
        if not conn:
            return
        try:
            cursor = conn.cursor()
            cursor.execute('DELETE FROM user_info WHERE id=?', (row_id,))
            conn.commit()
            QMessageBox.information(self, "成功", "数据删除成功！")
            # 刷新表格
            self.load_data_to_table()
            self.status_bar.showMessage(f"删除ID为{row_id}的数据成功", 3000)
        except Exception as e:
            QMessageBox.critical(self, "错误", f"删除数据失败：{str(e)}")
        finally:
            conn.close()

    def delete_batch_rows(self):
        """批量删除选中的多行数据"""
        selected_rows = self.table.selectionModel().selectedRows()
        if not selected_rows:
            QMessageBox.warning(self, "提示", "请先选中要删除的行！")
            return
        
        # 收集选中行ID
        row_ids = [self.table.item(row.row(), 0).text() for row in selected_rows]
        # 二次确认
        if not QMessageBox.question(self, "确认", f"确定要删除选中的{len(row_ids)}条数据吗？",
                                   QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No):
            return
        
        conn = get_db_connection()
        if not conn:
            return
        try:
            cursor = conn.cursor()
            # 批量删除
            cursor.executemany('DELETE FROM user_info WHERE id=?', [(id_,) for id_ in row_ids])
            conn.commit()
            QMessageBox.information(self, "成功", f"批量删除{len(row_ids)}条数据成功！")
            # 刷新表格
            self.load_data_to_table()
            self.status_bar.showMessage(f"批量删除{len(row_ids)}条数据成功", 3000)
        except Exception as e:
            QMessageBox.critical(self, "错误", f"批量删除失败：{str(e)}")
        finally:
            conn.close()

    def clear_all_data(self):
        """清空所有数据（高危操作）"""
        # 双重确认
        if not QMessageBox.question(self, "警告", "确定要清空所有数据吗？此操作不可恢复！",
                                   QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No):
            return
        if not QMessageBox.question(self, "最终确认", "再次确认：清空所有数据？",
                                   QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No):
            return
        
        conn = get_db_connection()
        if not conn:
            return
        try:
            cursor = conn.cursor()
            cursor.execute('DELETE FROM user_info')
            conn.commit()
            QMessageBox.information(self, "成功", "所有数据已清空！")
            # 刷新表格
            self.load_data_to_table()
            self.status_bar.showMessage("所有数据已清空", 3000)
        except Exception as e:
            QMessageBox.critical(self, "错误", f"清空数据失败：{str(e)}")
        finally:
            conn.close()

    # ========== 导出/备份 ==========
    def export_data(self):
        """导出表格数据为CSV"""
        # 获取所有数据
        conn = get_db_connection()
        if not conn:
            return
        cursor = conn.cursor()
        cursor.execute('SELECT id, username, phone, create_time FROM user_info ORDER BY id DESC')
        all_data = cursor.fetchall()
        conn.close()
        
        if not all_data:
            QMessageBox.warning(self, "提示", "暂无数据可导出！")
            return
        
        # 选择保存路径
        save_path, _ = QFileDialog.getSaveFileName(
            self, "导出CSV文件", f"user_info_{datetime.now().strftime('%Y%m%d')}.csv",
            "CSV Files (*.csv);;All Files (*.*)"
        )
        if not save_path:
            return
        
        # 导出
        success, msg = export_to_csv(all_data, save_path)
        if success:
            QMessageBox.information(self, "成功", msg)
            self.status_bar.showMessage(msg, 3000)
        else:
            QMessageBox.critical(self, "错误", msg)

    def backup_db(self):
        """备份数据库"""
        success, msg = backup_database()
        if success:
            QMessageBox.information(self, "成功", msg)
        else:
            QMessageBox.warning(self, "提示", msg)
        self.status_bar.showMessage(msg, 3000)

    # ========== 表单/表格交互 ==========
    def reset_form(self):
        """重置录入表单"""
        self.id_input.clear()
        self.username_input.clear()
        self.phone_input.clear()
        self.submit_btn.setEnabled(True)
        self.update_btn.setEnabled(False)
        self.username_input.setFocus()

    def on_table_select(self):
        """表格选中行变化时的处理"""
        selected_rows = self.table.selectionModel().selectedRows()
        if selected_rows:
            # 显示选中行数
            self.status_bar.showMessage(f"已选中{len(selected_rows)}行数据", 0)
            # 启用修改按钮（仅选中单行时）
            self.update_btn.setEnabled(len(selected_rows) == 1)
        else:
            self.status_bar.showMessage("未选中任何数据", 0)
            self.update_btn.setEnabled(False)

    def on_table_double_click(self, index):
        """双击表格行，填充到修改表单"""
        row_idx = index.row()
        # 获取行数据
        row_id = self.table.item(row_idx, 0).text()
        username = self.table.item(row_idx, 1).text()
        phone = self.table.item(row_idx, 2).text()
        
        # 填充到表单
        self.id_input.setText(row_id)
        self.username_input.setText(username)
        self.phone_input.setText(phone)
        # 切换按钮状态
        self.submit_btn.setEnabled(False)
        self.update_btn.setEnabled(True)
        self.status_bar.showMessage(f"已加载ID为{row_id}的数据到修改表单", 3000)

# ===================== 程序入口 =====================
if __name__ == "__main__":
    app = QApplication(sys.argv)
    # 设置应用风格和字体
    app.setStyle("Fusion")
    font = QFont("Microsoft YaHei", 9)
    app.setFont(font)
    
    # 设置全局调色板（浅蓝主题）
    palette = QPalette()
    palette.setColor(QPalette.ColorRole.Window, QColor(245, 248, 250))
    palette.setColor(QPalette.ColorRole.WindowText, QColor(51, 51, 51))
    app.setPalette(palette)
    
    # 创建并显示窗口
    window = InfoManageWindow()
    window.show()
    sys.exit(app.exec())