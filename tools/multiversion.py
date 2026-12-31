#!/usr/bin/env python3
"""Build each supported Minecraft version in an isolated copy of the source tree."""
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parent.parent
WORK = ROOT / 'build/multiversion'
TARGETS = {'1.21': '0.102.0+1.21', '26.3': '0.161.0+26.3', '26.4.1': '0.170.1+26.4.1'}
COVERS = {'1.21': ['1.21.1'], '26.4.1': ['26.4']}
SKIP = set()
MOD_ID = 'regioncast'

def mod_version():
    return re.search(r'^mod_version=(.+)$', (ROOT / 'gradle.properties').read_text(), re.M)[1].strip()

def rewrite_java(text):
    text = text.replace('ResourceLocation', 'Identifier').replace('.dimension().location()', '.dimension().identifier()')
    text = text.replace('.requires(s -> s.hasPermission(2))', '.requires(Commands.hasPermission(Commands.LEVEL_GAMEMASTERS))')
    text = re.sub(r'\.getList\(("[^"]+"),\s*(?:Tag\.)?TAG_COMPOUND\)', r'.getListOrEmpty(\1)', text)
    text = re.sub(r'\.getCompound\(([^()]*)\)', r'.getCompoundOrEmpty(\1)', text)
    text = re.sub(r'\.getString\(("[^"]*")\)', r'.getStringOr(\1, "")', text)
    text = re.sub(r'\.getInt\(("[^"]*")\)', r'.getIntOr(\1, 0)', text)
    text = re.sub(r'\.getLong\(("[^"]*")\)', r'.getLongOr(\1, 0L)', text)
    text = re.sub(r'\.getLongArray\(("[^"]*")\)', r'.getLongArray(\1).orElse(new long[0])', text)
    text = re.sub(r'\.contains\(("[^"]*"),\s*(?:Tag\.)?TAG_\w+\)', r'.contains(\1)', text)
    text = text.replace('.getGameProfile().getName()', '.getGameProfile().name()')
    text = text.replace('.getAllKeys()', '.keySet()')
    text = text.replace('PayloadTypeRegistry.playS2C()', 'PayloadTypeRegistry.clientboundPlay()')
    text = text.replace('PayloadTypeRegistry.playC2S()', 'PayloadTypeRegistry.serverboundPlay()')
    text = text.replace('.requires(src -> src.hasPermission(2))', '.requires(Commands.hasPermission(Commands.LEVEL_GAMEMASTERS))')
    text = text.replace('ctx.getSource().hasPermission(2)', 'Commands.LEVEL_GAMEMASTERS.check(ctx.getSource().permissions())')
    text = text.replace('BuiltInRegistries.BLOCK.get(Identifier.parse(id))', 'BuiltInRegistries.BLOCK.getValue(Identifier.parse(id))')
    text = text.replace('new ClickEvent(ClickEvent.Action.RUN_COMMAND, ', 'new ClickEvent.RunCommand(')
    text = text.replace('new HoverEvent(HoverEvent.Action.SHOW_TEXT, ', 'new HoverEvent.ShowText(')
    return text

def build(version, errors_only=False):
    target = WORK / version
    if target.exists():
        shutil.rmtree(target)
    target.mkdir(parents=True)
    for name in ['src', 'gradle', 'gradlew', 'build.gradle', 'settings.gradle', 'gradle.properties', 'LICENSE']:
        source, destination = ROOT / name, target / name
        if source.is_dir():
            shutil.copytree(source, destination)
        elif source.is_file():
            shutil.copy2(source, destination)
    props = target / 'gradle.properties'
    text = props.read_text()
    text = re.sub(r'^minecraft_version=.*$', 'minecraft_version=' + version, text, flags=re.M)
    text = re.sub(r'^fabric_api_version=.*$', 'fabric_api_version=' + TARGETS[version], text, flags=re.M)
    manifest = target / 'src/main/resources/fabric.mod.json'
    metadata = json.loads(manifest.read_text())
    metadata['depends']['minecraft'] = '>=1.21 <=1.21.1' if version == '1.21' else version
    if version in ('26.3', '26.4.1'):
        text = re.sub(r'^loader_version=.*$', 'loader_version=0.19.5', text, flags=re.M)
        text = re.sub(r'^modmenu_version=.*$', 'modmenu_version=21.0.0', text, flags=re.M)
        metadata['depends'].update(java='>=25', fabricloader='>=0.19.5')
        gradle = target / 'build.gradle'
        content = gradle.read_text().replace("id 'net.fabricmc.fabric-loom-remap'", "id 'net.fabricmc.fabric-loom'")
        content = re.sub(r'^\s*mappings loom\.officialMojangMappings\(\)\s*\n', '\n', content, flags=re.M)
        content = content.replace('modImplementation ', 'implementation ').replace('modCompileOnly ', 'compileOnly ')
        content = content.replace('it.options.release = 21', 'it.options.release = 25')
        content = content.replace('JavaVersion.VERSION_21', 'JavaVersion.VERSION_25')
        content = content.replace('JavaLanguageVersion.of(21)', 'JavaLanguageVersion.of(25)')
        gradle.write_text(content)
        wrapper = target / 'gradle/wrapper/gradle-wrapper.properties'
        wrapper.write_text(re.sub(r'gradle-[\d.]+-bin.zip', 'gradle-9.6.0-bin.zip', wrapper.read_text()))
        for java in (target / 'src').rglob('*.java'):
            java.write_text(rewrite_java(java.read_text()))
        variant = ROOT / 'variants' / '26.3'
        if variant.exists():
            shutil.copytree(variant, target, dirs_exist_ok=True)
    if version == '26.4.1':
        text = text.replace('loader_version=0.19.5', 'loader_version=0.20.1')
        text = re.sub(r'^loom_version=.*$', 'loom_version=1.19.7', text, flags=re.M)
        wrapper.write_text(wrapper.read_text().replace('9.6.0-bin', '9.8.0-bin'))
        metadata['depends'].update(minecraft='>=26.4 <=26.4.1', fabricloader='>=0.20.1')
        for java in (target / 'src').rglob('*.java'):
            code = java.read_text()
            for kind in ('String', 'Integer', 'Long'):
                code = code.replace(f'com.mojang.brigadier.arguments.{kind}ArgumentType',
                                    f'net.minecraft.commands.arguments.{kind}Argument')
                code = code.replace(f'{kind}ArgumentType.', f'{kind}Argument.')
            code = code.replace('Commands.LEVEL_', 'net.minecraft.commands.CommandPermissionLevels.LEVEL_')
            code = code.replace('source -> xyz.w4ve.regioncast.PermissionChecks.allowed(source, permissionLevel())',
                                'net.fabricmc.fabric.api.permission.v1.PermissionPredicates.custom(ctx -> ctx.permissionLevel().id() >= permissionLevel(), false)')
            code = code.replace('GuiGraphicsExtractor graphics, int mouseX, int mouseY, float partialTick)', 'GuiGraphicsExtractor graphics)')
            code = code.replace('super.extractRenderState(graphics, mouseX, mouseY, partialTick);',
                                'super.extractRenderState(graphics);\n\t\tint mouseX = graphics.mouseX(), mouseY = graphics.mouseY();')
            code = code.replace('net.minecraft.client.renderer.RenderPipelines.GUI_TEXTURED', 'net.minecraft.client.gui.GuiPipeline.TEXTURED')
            # 26.4 stores all three vanilla dimensions under dimensions/minecraft.
            if java.name == 'Dim.java':
                code = code.replace('"minecraft:overworld", ""', '"minecraft:overworld", "dimensions/minecraft/overworld"')
                code = code.replace('"DIM-1"', '"dimensions/minecraft/the_nether"').replace('"DIM1"', '"dimensions/minecraft/the_end"')
            if java.name in ('RegionPathsTest.java', 'RegionCopierTest.java', 'RegionScannerTest.java', 'UpdateServiceTest.java'):
                code = re.sub(r'"(region|poi|entities)(?="|/r\.)', r'"dimensions/minecraft/overworld/\1', code)
                code = code.replace('"DIM-1/', '"dimensions/minecraft/the_nether/').replace('"DIM1/', '"dimensions/minecraft/the_end/')
            java.write_text(code)
        shutil.copytree(ROOT / 'variants/26.4', target, dirs_exist_ok=True)
    props.write_text(text)
    manifest.write_text(json.dumps(metadata, indent=2) + '\n')
    java_home = Path(os.environ.get('JAVA_HOME_25_X64', str(Path.home() / '.local/opt/jdk-25'))) if version in ('26.3', '26.4.1') else Path(os.environ.get('JAVA_HOME', str(Path.home() / '.local/opt/jdk-21')))
    if not java_home.is_dir():
        raise RuntimeError('JDK not found: ' + str(java_home))
    task = 'classes' if errors_only else 'build'
    print(f'{version}: building {MOD_ID}', flush=True)
    result = subprocess.run(['./gradlew', task, 'compileClientJava', '--console=plain', '-q'], cwd=target,
                            env={**os.environ, 'JAVA_HOME': str(java_home)}, text=True, capture_output=True)
    log = target / 'build.log'
    log.write_text(result.stdout + result.stderr)
    if result.returncode:
        print(log.read_text())
        print('FAILED; full output:', log)
        return False
    if not errors_only:
        jars = [jar for jar in (target / 'build/libs').glob('*.jar') if 'sources' not in jar.name and 'dev' not in jar.name]
        if len(jars) != 1:
            raise RuntimeError('Expected one output jar, found: ' + str(jars))
        output = WORK / f'{MOD_ID}-{mod_version()}+{version}.jar'
        shutil.copy2(jars[0], output)
        print('OK:', output.name, flush=True)
    return True

def main():
    wanted = [arg for arg in sys.argv[1:] if not arg.startswith('--')] or list(TARGETS)
    success = True
    for version in wanted:
        if version not in TARGETS:
            raise ValueError('Unknown Minecraft version: ' + version)
        success = build(version, '--errors' in sys.argv) and success
    return 0 if success else 1

if __name__ == '__main__':
    raise SystemExit(main())
