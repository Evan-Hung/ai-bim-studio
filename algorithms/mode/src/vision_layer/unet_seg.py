"""建筑表面构件语义分割网络 (基于 UNet 架构)

用于在 Phase 3 的视觉模态中，第一步将整张建筑照片中的
“背景”、“承重柱”、“承重梁”、“非承重墙体” 像素级地分割开来。
有了这个 Mask 上下文，后序的 Crack YOLO 才能判断裂缝的致命程度。
"""

import torch
import torch.nn as nn
import torch.nn.functional as F

class DoubleConv(nn.Module):
    """UNet 的基础模块：(Conv2d -> BatchNorm -> ReLU) * 2"""
    def __init__(self, in_channels, out_channels):
        super().__init__()
        self.double_conv = nn.Sequential(
            nn.Conv2d(in_channels, out_channels, kernel_size=3, padding=1),
            nn.BatchNorm2d(out_channels),
            nn.ReLU(inplace=True),
            nn.Conv2d(out_channels, out_channels, kernel_size=3, padding=1),
            nn.BatchNorm2d(out_channels),
            nn.ReLU(inplace=True)
        )

    def forward(self, x):
        return self.double_conv(x)

class BuildingUNet(nn.Module):
    """
    针对建筑构件分割的 UNet 模型。
    由于只做概念验证和演示，采用轻量级配置 (特征通道 16/32/64/128)。
    """
    def __init__(self, in_channels=3, num_classes=4):
        """
        num_classes: 例如 4 类 
        (0: 背景, 1: 柱子, 2: 梁, 3: 墙体)
        """
        super().__init__()
        
        # 下采样路径 (Encoder)
        self.inc = DoubleConv(in_channels, 16)
        self.down1 = nn.Sequential(nn.MaxPool2d(2), DoubleConv(16, 32))
        self.down2 = nn.Sequential(nn.MaxPool2d(2), DoubleConv(32, 64))
        self.down3 = nn.Sequential(nn.MaxPool2d(2), DoubleConv(64, 128))
        
        # 上采样路径 (Decoder) - 使用反卷积
        self.up1 = nn.ConvTranspose2d(128, 64, kernel_size=2, stride=2)
        self.conv_up1 = DoubleConv(128, 64) # concat 后 channel 翻倍
        
        self.up2 = nn.ConvTranspose2d(64, 32, kernel_size=2, stride=2)
        self.conv_up2 = DoubleConv(64, 32)
        
        self.up3 = nn.ConvTranspose2d(32, 16, kernel_size=2, stride=2)
        self.conv_up3 = DoubleConv(32, 16)
        
        # 输出分类头
        self.outc = nn.Conv2d(16, num_classes, kernel_size=1)

    def forward(self, x):
        # Encoder
        x1 = self.inc(x)
        x2 = self.down1(x1)
        x3 = self.down2(x2)
        x4 = self.down3(x3)
        
        # Decoder (含 Skip Connection 拼接)
        x = self.up1(x4)
        x = torch.cat([x3, x], dim=1) # 拼接通道
        x = self.conv_up1(x)
        
        x = self.up2(x)
        x = torch.cat([x2, x], dim=1)
        x = self.conv_up2(x)
        
        x = self.up3(x)
        x = torch.cat([x1, x], dim=1)
        x = self.conv_up3(x)
        
        logits = self.outc(x)
        return logits

if __name__ == "__main__":
    # 测试 UNet 张量维度流转
    # 模拟输入一张 256x256 的无人机巡检照片 (Batch=2)
    mock_img = torch.randn(2, 3, 256, 256)
    
    seg_model = BuildingUNet(num_classes=4)
    out_mask_logits = seg_model(mock_img)
    
    # 获取每个像素预测概率最高的类别 ID
    predicted_mask = torch.argmax(out_mask_logits, dim=1)
    
    print(f"输入图像维度: {mock_img.shape}")
    print(f"输出分割 Mask 维度 (Logits): {out_mask_logits.shape}")
    print(f"最终输出每个像素的具体构件类别: {predicted_mask.shape} (值范围: 0-3)")
