// Sample Java file 2 - Modified (renamed variables)
// Sorting implementation with different names

public class ArraySorter {
    
    // Bubble sorting method
    public static void sortBubble(int[] arr) {
        int size = arr.length;
        
        for (int x = 0; x < size - 1; x++) {
            for (int y = 0; y < size - x - 1; y++) {
                if (arr[y] > arr[y + 1]) {
                    // Exchange elements
                    int temporary = arr[y];
                    arr[y] = arr[y + 1];
                    arr[y + 1] = temporary;
                }
            }
        }
    }
    
    // Selection sorting method
    public static void sortSelection(int[] arr) {
        int size = arr.length;
        
        for (int x = 0; x < size - 1; x++) {
            int smallestIndex = x;
            
            for (int y = x + 1; y < size; y++) {
                if (arr[y] < arr[smallestIndex]) {
                    smallestIndex = y;
                }
            }
            
            // Exchange elements
            int temporary = arr[smallestIndex];
            arr[smallestIndex] = arr[x];
            arr[x] = temporary;
        }
    }
    
    // Binary search method
    public static int searchBinary(int[] arr, int value) {
        int start = 0;
        int end = arr.length - 1;
        
        while (start <= end) {
            int middle = start + (end - start) / 2;
            
            if (arr[middle] == value) {
                return middle;
            }
            
            if (arr[middle] < value) {
                start = middle + 1;
            } else {
                end = middle - 1;
            }
        }
        
        return -1;
    }
    
    public static void main(String[] args) {
        int[] data = {64, 34, 25, 12, 22, 11, 90};
        
        sortBubble(data);
        System.out.println("Sorted array: ");
        for (int item : data) {
            System.out.print(item + " ");
        }
    }
}
