import java.io.*;
import java.util.*;
import java.awt.image.BufferedImage;
import javax.imageio.ImageIO;
import javax.xml.parsers.DocumentBuilderFactory;
import org.w3c.dom.Element;
class CheckIcon {
    public static void main(String[] args) throws Exception {
        for (String file : args) {
            BufferedImage img = ImageIO.read(new File(file+".png"));
            var nodes = DocumentBuilderFactory.newInstance().newDocumentBuilder().parse(new File(file+".xml")).getElementsByTagName("node");
            boolean found=false;
            for (int i=0;i<nodes.getLength();i++) {
                Element e=(Element)nodes.item(i);
                if(!e.getAttribute("text").startsWith("App icon") && !e.getAttribute("content-desc").startsWith("App icon")) continue;
                found=true;
                int[] rect=Arrays.stream(e.getAttribute("bounds").substring(1).split("[^0-9]+")).mapToInt(Integer::parseInt).toArray();
                int orange=0;
                Map<Integer,Integer> colors=new HashMap<>();
                for(int x=rect[0];x<rect[2];x++) for(int y=rect[1];y<rect[3];y++) {
                    int rgb=img.getRGB(x,y)&0xffffff;
                    if (rgb==0xff8800) orange++;
                    colors.merge(rgb,1,Integer::sum);
                }
                System.out.printf("%s %s orange=%d ",file,Arrays.toString(rect),orange);
                colors.entrySet().stream().sorted(Map.Entry.<Integer,Integer>comparingByValue().reversed()).limit(5).forEach(c->System.out.printf("#%06x %d ",c.getKey(),c.getValue()));
                System.out.println();
                boolean original=file.endsWith("-disabled") || file.endsWith("pack-drawer") || file.endsWith("homeOnly-drawer");
                if (original ? orange<9000 || colors.getOrDefault(0x172c4b,0)<2500 : orange!=0 || colors.values().stream().noneMatch(count->count>5100 && count<5500))
                    throw new AssertionError("Unexpected icon artwork in "+file);
                break;
            }
            if (!found) throw new AssertionError("Missing test icon in "+file);
        }
    }
}
