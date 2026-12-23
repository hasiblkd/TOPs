// let calMulti=function(num1,num2) {
//     let ans=num1*num2
//     console.log("Multipication is ",ans);
    
// }
// calMulti(2,3)

// Que-1

let calcBillUnite=function(unit) {
    let finalAmt
    if (unit<=100){
        finalAmt= unit*2
        
    }
    else if(unit<=200){
        finalAmt=(100*2)+((unit-100)*3)
    }
    else{
        finalAmt=(100*2)+(100*3)+((unit-200)*5)
        
    }
    return finalAmt
}
console.log("Amount is",calcBillUnite(80));
console.log("Amount is",calcBillUnite(150));
console.log("Amount is",calcBillUnite(250));



// Que-2



let studentResult= function(marks){
    if (marks<0 || marks >101) {
        console.log("Invalid Input.....");
        
    } else {
        if (marks>=0 && marks<=35){
            console.log("1. Fail...");
            
        }else if(marks>36 && marks<=50){
            console.log("2. Third Division...");
        }else if(marks>51 && marks<=70){
            console.log("3. Second Division...");
        }else if(marks>71 && marks<=90){
            console.log("4. Frist Division...");
        }else if(marks>91 && marks<=100){
            console.log("5. Distinction...");
        }
    }
}
studentResult(34)
studentResult(50)
studentResult(0)
studentResult(-5)
studentResult(88)
studentResult(94)