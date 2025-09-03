#!/usr/bin/env node

/**
 * System requirements checker for AI Girlfriend Assistant
 * Validates system compatibility before installation
 */

const os = require('os');
const fs = require('fs');
const path = require('path');
const { execSync } = require('child_process');

class SystemRequirementsChecker {
    constructor() {
        this.requirements = {
            os: {
                windows: {
                    minVersion: '10.0.0',
                    architecture: 'x64'
                },
                darwin: {
                    minVersion: '10.14.0',
                    architecture: ['x64', 'arm64']
                },
                linux: {
                    minVersion: '18.04', // Ubuntu LTS
                    architecture: 'x64'
                }
            },
            hardware: {
                minRam: 8 * 1024 * 1024 * 1024, // 8GB
                recommendedRam: 16 * 1024 * 1024 * 1024, // 16GB
                minDiskSpace: 10 * 1024 * 1024 * 1024, // 10GB
                recommendedDiskSpace: 50 * 1024 * 1024 * 1024, // 50GB
                minCpuCores: 4,
                recommendedCpuCores: 8
            },
            software: {
                node: {
                    minVersion: '16.0.0'
                },
                python: {
                    minVersion: '3.8.0'
                },
                gpu: {
                    nvidia: {
                        minVram: 4 * 1024 * 1024 * 1024, // 4GB
                        recommendedVram: 8 * 1024 * 1024 * 1024 // 8GB
                    }
                }
            }
        };
        
        this.checkResults = {
            passed: [],
            warnings: [],
            failed: [],
            recommendations: []
        };
    }
    
    async checkAll() {
        console.log('🔍 Checking system requirements for AI Girlfriend Assistant...\n');
        
        await this.checkOperatingSystem();
        await this.checkHardware();
        await this.checkSoftware();
        await this.checkGPU();
        await this.checkDiskSpace();
        await this.checkNetworkConnectivity();
        
        this.generateReport();
        
        return this.checkResults;
    }
    
    async checkOperatingSystem() {
        console.log('🖥️  Checking operating system...');
        
        const platform = os.platform();
        const release = os.release();
        const arch = os.arch();
        
        console.log(`  Platform: ${platform}`);
        console.log(`  Release: ${release}`);
        console.log(`  Architecture: ${arch}`);
        
        const osReq = this.requirements.os[platform];
        
        if (!osReq) {
            this.checkResults.failed.push({
                category: 'Operating System',
                issue: `Unsupported operating system: ${platform}`,
                solution: 'This application requires Windows 10+, macOS 10.14+, or Ubuntu 18.04+'
            });
            return;
        }
        
        // Check architecture
        const supportedArch = Array.isArray(osReq.architecture) ? osReq.architecture : [osReq.architecture];
        if (!supportedArch.includes(arch)) {
            this.checkResults.failed.push({
                category: 'Operating System',
                issue: `Unsupported architecture: ${arch}`,
                solution: `This application requires ${supportedArch.join(' or ')} architecture`
            });
            return;
        }
        
        // Check version (simplified check)
        if (platform === 'win32') {
            const version = release.split('.').map(Number);
            const minVersion = osReq.minVersion.split('.').map(Number);
            
            if (version[0] < minVersion[0] || (version[0] === minVersion[0] && version[1] < minVersion[1])) {
                this.checkResults.failed.push({
                    category: 'Operating System',
                    issue: `Windows version ${release} is too old`,
                    solution: `Please upgrade to Windows ${osReq.minVersion} or later`
                });
                return;
            }
        }
        
        this.checkResults.passed.push({
            category: 'Operating System',
            message: `${platform} ${release} (${arch}) is supported`
        });
    }
    
    async checkHardware() {
        console.log('🔧 Checking hardware requirements...');
        
        // Check RAM
        const totalRam = os.totalmem();
        const freeRam = os.freemem();
        
        console.log(`  Total RAM: ${this.formatBytes(totalRam)}`);
        console.log(`  Free RAM: ${this.formatBytes(freeRam)}`);
        
        if (totalRam < this.requirements.hardware.minRam) {
            this.checkResults.failed.push({
                category: 'Hardware',
                issue: `Insufficient RAM: ${this.formatBytes(totalRam)}`,
                solution: `At least ${this.formatBytes(this.requirements.hardware.minRam)} RAM is required`
            });
        } else if (totalRam < this.requirements.hardware.recommendedRam) {
            this.checkResults.warnings.push({
                category: 'Hardware',
                issue: `RAM below recommended: ${this.formatBytes(totalRam)}`,
                recommendation: `${this.formatBytes(this.requirements.hardware.recommendedRam)} RAM is recommended for optimal performance`
            });
        } else {
            this.checkResults.passed.push({
                category: 'Hardware',
                message: `RAM: ${this.formatBytes(totalRam)} (sufficient)`
            });
        }
        
        // Check CPU
        const cpus = os.cpus();
        const cpuCount = cpus.length;
        const cpuModel = cpus[0]?.model || 'Unknown';
        
        console.log(`  CPU: ${cpuModel}`);
        console.log(`  CPU Cores: ${cpuCount}`);
        
        if (cpuCount < this.requirements.hardware.minCpuCores) {
            this.checkResults.warnings.push({
                category: 'Hardware',
                issue: `CPU cores below minimum: ${cpuCount}`,
                recommendation: `At least ${this.requirements.hardware.minCpuCores} CPU cores are recommended`
            });
        } else if (cpuCount < this.requirements.hardware.recommendedCpuCores) {
            this.checkResults.warnings.push({
                category: 'Hardware',
                issue: `CPU cores below recommended: ${cpuCount}`,
                recommendation: `${this.requirements.hardware.recommendedCpuCores} CPU cores are recommended for optimal performance`
            });
        } else {
            this.checkResults.passed.push({
                category: 'Hardware',
                message: `CPU: ${cpuCount} cores (sufficient)`
            });
        }
    }
    
    async checkSoftware() {
        console.log('💻 Checking software dependencies...');
        
        // Check Node.js
        try {
            const nodeVersion = execSync('node --version', { encoding: 'utf8' }).trim().substring(1);
            console.log(`  Node.js: ${nodeVersion}`);
            
            if (this.compareVersions(nodeVersion, this.requirements.software.node.minVersion) < 0) {
                this.checkResults.failed.push({
                    category: 'Software',
                    issue: `Node.js version ${nodeVersion} is too old`,
                    solution: `Please install Node.js ${this.requirements.software.node.minVersion} or later`
                });
            } else {
                this.checkResults.passed.push({
                    category: 'Software',
                    message: `Node.js: ${nodeVersion} (sufficient)`
                });
            }
        } catch (error) {
            this.checkResults.failed.push({
                category: 'Software',
                issue: 'Node.js is not installed',
                solution: `Please install Node.js ${this.requirements.software.node.minVersion} or later`
            });
        }
        
        // Check Python
        try {
            const pythonVersion = execSync('python --version', { encoding: 'utf8' }).trim().split(' ')[1];
            console.log(`  Python: ${pythonVersion}`);
            
            if (this.compareVersions(pythonVersion, this.requirements.software.python.minVersion) < 0) {
                this.checkResults.warnings.push({
                    category: 'Software',
                    issue: `Python version ${pythonVersion} is old`,
                    recommendation: `Python ${this.requirements.software.python.minVersion} or later is recommended`
                });
            } else {
                this.checkResults.passed.push({
                    category: 'Software',
                    message: `Python: ${pythonVersion} (sufficient)`
                });
            }
        } catch (error) {
            // Try python3
            try {
                const pythonVersion = execSync('python3 --version', { encoding: 'utf8' }).trim().split(' ')[1];
                console.log(`  Python3: ${pythonVersion}`);
                
                if (this.compareVersions(pythonVersion, this.requirements.software.python.minVersion) < 0) {
                    this.checkResults.warnings.push({
                        category: 'Software',
                        issue: `Python version ${pythonVersion} is old`,
                        recommendation: `Python ${this.requirements.software.python.minVersion} or later is recommended`
                    });
                } else {
                    this.checkResults.passed.push({
                        category: 'Software',
                        message: `Python: ${pythonVersion} (sufficient)`
                    });
                }
            } catch (error2) {
                this.checkResults.warnings.push({
                    category: 'Software',
                    issue: 'Python is not installed',
                    recommendation: `Python ${this.requirements.software.python.minVersion} or later is recommended for full functionality`
                });
            }
        }
    }
    
    async checkGPU() {
        console.log('🎮 Checking GPU capabilities...');
        
        try {
            if (os.platform() === 'win32') {
                // Check for NVIDIA GPU on Windows
                const gpuInfo = execSync('wmic path win32_VideoController get name', { encoding: 'utf8' });
                console.log(`  GPU Info: ${gpuInfo.replace(/\s+/g, ' ').trim()}`);
                
                if (gpuInfo.toLowerCase().includes('nvidia')) {
                    this.checkResults.passed.push({
                        category: 'GPU',
                        message: 'NVIDIA GPU detected (hardware acceleration available)'
                    });
                    
                    // Try to get VRAM info
                    try {
                        const vramInfo = execSync('nvidia-smi --query-gpu=memory.total --format=csv,noheader,nounits', { encoding: 'utf8' });
                        const vramMB = parseInt(vramInfo.trim());
                        const vramBytes = vramMB * 1024 * 1024;
                        
                        console.log(`  VRAM: ${this.formatBytes(vramBytes)}`);
                        
                        if (vramBytes < this.requirements.software.gpu.nvidia.minVram) {
                            this.checkResults.warnings.push({
                                category: 'GPU',
                                issue: `GPU VRAM below minimum: ${this.formatBytes(vramBytes)}`,
                                recommendation: `At least ${this.formatBytes(this.requirements.software.gpu.nvidia.minVram)} VRAM is recommended for image generation`
                            });
                        } else {
                            this.checkResults.passed.push({
                                category: 'GPU',
                                message: `VRAM: ${this.formatBytes(vramBytes)} (sufficient for hardware acceleration)`
                            });
                        }
                    } catch (error) {
                        this.checkResults.warnings.push({
                            category: 'GPU',
                            issue: 'Could not determine GPU VRAM',
                            recommendation: 'Ensure NVIDIA drivers are properly installed'
                        });
                    }
                } else {
                    this.checkResults.warnings.push({
                        category: 'GPU',
                        issue: 'No NVIDIA GPU detected',
                        recommendation: 'An NVIDIA GPU is recommended for optimal image generation performance'
                    });
                }
            } else {
                this.checkResults.warnings.push({
                    category: 'GPU',
                    issue: 'GPU check not implemented for this platform',
                    recommendation: 'GPU acceleration may not be available'
                });
            }
        } catch (error) {
            this.checkResults.warnings.push({
                category: 'GPU',
                issue: 'Could not check GPU capabilities',
                recommendation: 'GPU acceleration may not be available'
            });
        }
    }
    
    async checkDiskSpace() {
        console.log('💾 Checking disk space...');
        
        try {
            const stats = fs.statSync(process.cwd());
            // This is a simplified check - in a real implementation,
            // you'd want to check the actual available space on the target drive
            
            this.checkResults.recommendations.push({
                category: 'Disk Space',
                message: `Ensure at least ${this.formatBytes(this.requirements.hardware.minDiskSpace)} of free disk space is available`,
                details: `${this.formatBytes(this.requirements.hardware.recommendedDiskSpace)} is recommended for models and generated content`
            });
        } catch (error) {
            this.checkResults.warnings.push({
                category: 'Disk Space',
                issue: 'Could not check disk space',
                recommendation: `Ensure at least ${this.formatBytes(this.requirements.hardware.minDiskSpace)} of free space is available`
            });
        }
    }
    
    async checkNetworkConnectivity() {
        console.log('🌐 Checking network connectivity...');
        
        try {
            // Simple connectivity check
            const { execSync } = require('child_process');
            
            if (os.platform() === 'win32') {
                execSync('ping -n 1 8.8.8.8', { timeout: 5000 });
            } else {
                execSync('ping -c 1 8.8.8.8', { timeout: 5000 });
            }
            
            this.checkResults.passed.push({
                category: 'Network',
                message: 'Internet connectivity available'
            });
        } catch (error) {
            this.checkResults.warnings.push({
                category: 'Network',
                issue: 'No internet connectivity detected',
                recommendation: 'Internet connection is required for model downloads and updates'
            });
        }
    }
    
    generateReport() {
        console.log('\n📋 System Requirements Check Report');
        console.log('=====================================\n');
        
        if (this.checkResults.passed.length > 0) {
            console.log('✅ PASSED:');
            this.checkResults.passed.forEach(item => {
                console.log(`  • ${item.category}: ${item.message}`);
            });
            console.log();
        }
        
        if (this.checkResults.warnings.length > 0) {
            console.log('⚠️  WARNINGS:');
            this.checkResults.warnings.forEach(item => {
                console.log(`  • ${item.category}: ${item.issue}`);
                if (item.recommendation) {
                    console.log(`    Recommendation: ${item.recommendation}`);
                }
            });
            console.log();
        }
        
        if (this.checkResults.failed.length > 0) {
            console.log('❌ FAILED:');
            this.checkResults.failed.forEach(item => {
                console.log(`  • ${item.category}: ${item.issue}`);
                console.log(`    Solution: ${item.solution}`);
            });
            console.log();
        }
        
        if (this.checkResults.recommendations.length > 0) {
            console.log('💡 RECOMMENDATIONS:');
            this.checkResults.recommendations.forEach(item => {
                console.log(`  • ${item.category}: ${item.message}`);
                if (item.details) {
                    console.log(`    Details: ${item.details}`);
                }
            });
            console.log();
        }
        
        // Overall assessment
        if (this.checkResults.failed.length === 0) {
            if (this.checkResults.warnings.length === 0) {
                console.log('🎉 Your system meets all requirements for AI Girlfriend Assistant!');
            } else {
                console.log('✅ Your system meets the minimum requirements, but some optimizations are recommended.');
            }
        } else {
            console.log('❌ Your system does not meet the minimum requirements. Please address the failed checks before installation.');
        }
    }
    
    compareVersions(version1, version2) {
        const v1parts = version1.split('.').map(Number);
        const v2parts = version2.split('.').map(Number);
        
        for (let i = 0; i < Math.max(v1parts.length, v2parts.length); i++) {
            const v1part = v1parts[i] || 0;
            const v2part = v2parts[i] || 0;
            
            if (v1part < v2part) return -1;
            if (v1part > v2part) return 1;
        }
        
        return 0;
    }
    
    formatBytes(bytes) {
        if (bytes === 0) return '0 Bytes';
        
        const k = 1024;
        const sizes = ['Bytes', 'KB', 'MB', 'GB', 'TB'];
        const i = Math.floor(Math.log(bytes) / Math.log(k));
        
        return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
    }
}

// Run check if called directly
if (require.main === module) {
    const checker = new SystemRequirementsChecker();
    checker.checkAll().then(results => {
        process.exit(results.failed.length > 0 ? 1 : 0);
    }).catch(error => {
        console.error('System check failed:', error);
        process.exit(1);
    });
}

module.exports = SystemRequirementsChecker;